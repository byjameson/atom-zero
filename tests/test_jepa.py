import pytest
import torch

from atomzero.jepa import (
    HaltingHead, LatentPredictor, StepEncoder, collapse_metrics, ema_update,
    excitation, fit_linear_map, halt_steps, halting_loss, jepa_loss, load_jepa,
    random_directions, rollout_latents, sadl_supply, save_jepa, sigreg,
    transmission, vicreg_terms)

torch.manual_seed(0)


def test_step_encoder_shapes_and_canonical_slots():
    encoder = StepEncoder(16, slots=3, heads=4)
    out = encoder(torch.randn(5, 7, 16))
    assert out.shape == (5, 3, 16)
    assert torch.allclose(out.mean(dim=-1), torch.zeros(5, 3), atol=1e-5)
    variance = out.var(dim=-1, unbiased=False)
    assert torch.allclose(variance, torch.ones(5, 3), atol=5e-3)


def test_step_encoder_rejects_bad_shape():
    with pytest.raises(ValueError):
        StepEncoder(16).forward(torch.randn(4, 16))


def test_step_encoder_mask_ignores_padding():
    torch.manual_seed(11)
    encoder = StepEncoder(16, slots=2, heads=4)
    real = torch.randn(1, 3, 16)
    padded = torch.cat([real, torch.randn(1, 5, 16) * 10], dim=1)
    mask = torch.tensor([[1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0]])
    assert torch.allclose(encoder(real), encoder(padded, mask), atol=1e-5)
    with pytest.raises(ValueError):
        encoder(padded, torch.zeros(1, 8))
    with pytest.raises(ValueError):
        encoder(padded, mask[:, :4])


def test_predictor_shape_and_causality():
    predictor = LatentPredictor(16, slots=2, heads=4)
    latents = torch.randn(2, 5, 2, 16)
    out = predictor(latents)
    assert out.shape == latents.shape
    changed = latents.clone()
    changed[:, 3:] += 5.0
    out_changed = predictor(changed)
    assert torch.allclose(out[:, :3], out_changed[:, :3], atol=1e-5)
    assert not torch.allclose(out[:, 4], out_changed[:, 4], atol=1e-3)


def test_jepa_loss_stops_the_target_gradient():
    prediction = torch.randn(3, 4, requires_grad=True)
    target = torch.randn(3, 4, requires_grad=True)
    jepa_loss(prediction, target).backward()
    assert prediction.grad is not None
    assert target.grad is None


def test_jepa_loss_rejects_shape_mismatch():
    with pytest.raises(ValueError):
        jepa_loss(torch.zeros(2, 3), torch.zeros(2, 4))


def test_ema_update_moves_target_toward_source():
    target = torch.nn.Linear(4, 4)
    source = torch.nn.Linear(4, 4)
    with torch.no_grad():
        for parameter in target.parameters():
            parameter.zero_()
    ema_update(target, source, decay=0.5)
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        assert torch.allclose(target_param, source_param.detach() * 0.5)


def test_sigreg_penalizes_collapse():
    gaussian = torch.randn(2000, 8)
    collapsed = torch.ones(2000, 8)
    directions = random_directions(8)
    good = sigreg(gaussian, directions)
    bad = sigreg(collapsed, directions)
    assert bad > good * 5
    assert bad > 0.05
    assert good < 0.05


def test_sigreg_is_deterministic_with_fixed_directions():
    z = torch.randn(100, 4)
    directions = random_directions(4)
    assert torch.equal(sigreg(z, directions), sigreg(z, directions))


def test_sigreg_edge_cases():
    assert float(sigreg(torch.randn(1, 4))) == 0.0
    with pytest.raises(ValueError):
        sigreg(torch.randn(10))


def test_fit_linear_map_recovers_a_known_map():
    torch.manual_seed(1)
    true_map = torch.randn(6, 4)
    source = torch.randn(300, 6)
    target = source @ true_map
    learned = fit_linear_map(source, target, ridge=1e-8)
    assert torch.allclose(learned, true_map, atol=1e-3)


def test_fit_linear_map_beats_the_mean_on_held_out_pairs():
    torch.manual_seed(2)
    source = torch.randn(120, 8)
    true_map = torch.randn(8, 5)
    target = source @ true_map + 0.1 * torch.randn(120, 5)
    train, test = slice(0, 100), slice(100, 120)
    mapping = fit_linear_map(source[train], target[train], ridge=1e-2)
    predicted = source[test] @ mapping
    rival = target[train].mean(dim=0).expand_as(target[test])
    assert torch.nn.functional.mse_loss(
        predicted, target[test]) < torch.nn.functional.mse_loss(
            rival, target[test])


def test_fit_linear_map_rejects_bad_shapes():
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(3), torch.randn(3, 2))
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(3, 2), torch.randn(4, 2))
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(0, 2), torch.randn(0, 2))


def test_rollout_latents_zero_steps_is_the_direct_pass():
    torch.manual_seed(3)
    predictor = LatentPredictor(16, slots=2, heads=4)
    latents = torch.randn(2, 5, 2, 16)
    assert torch.allclose(
        rollout_latents(predictor, latents, steps=0), predictor(latents))


def test_rollout_latents_feeds_back_predictions():
    torch.manual_seed(4)
    predictor = LatentPredictor(16, slots=2, heads=4)
    latents = torch.randn(2, 5, 2, 16)
    direct = predictor(latents)
    rolled = rollout_latents(predictor, latents, steps=2)
    assert rolled.shape == latents.shape
    assert not torch.allclose(rolled, direct)


def test_rollout_latents_rejects_negative_steps():
    with pytest.raises(ValueError):
        rollout_latents(
            LatentPredictor(8, slots=1), torch.randn(1, 3, 1, 8), steps=-1)


def test_vicreg_terms_penalize_collapse():
    variance, invariance = vicreg_terms(torch.ones(500, 6))
    assert variance > 0.5
    assert invariance < 1e-6


def test_vicreg_terms_are_small_for_isotropic_data():
    torch.manual_seed(5)
    variance, invariance = vicreg_terms(torch.randn(4000, 6))
    assert variance < 0.01
    assert invariance < 0.01


def test_vicreg_terms_penalize_correlated_dimensions():
    torch.manual_seed(6)
    x = torch.randn(3000, 1)
    _, invariance = vicreg_terms(torch.cat([x, 2 * x, -x], dim=1))
    assert invariance > 0.1


def test_vicreg_terms_reject_bad_shapes():
    with pytest.raises(ValueError):
        vicreg_terms(torch.randn(5))
    variance, invariance = vicreg_terms(torch.randn(1, 4))
    assert float(variance) == 0.0 and float(invariance) == 0.0


def test_halting_head_shapes_and_range():
    torch.manual_seed(7)
    head = HaltingHead(16)
    latents = torch.randn(3, 5, 2, 16)
    probabilities = head(latents)
    assert probabilities.shape == (3, 5)
    assert torch.all(probabilities > 0) and torch.all(probabilities < 1)
    with pytest.raises(ValueError):
        head(torch.randn(3, 5, 16))


def test_halting_loss_prefers_the_correct_stop():
    lengths = torch.tensor([2, 4])
    good = torch.tensor([[0.01, 0.99, 0.01, 0.01],
                         [0.01, 0.01, 0.01, 0.99]])
    bad = torch.tensor([[0.99, 0.01, 0.01, 0.01],
                        [0.99, 0.01, 0.01, 0.01]])
    assert halting_loss(good, lengths) < halting_loss(bad, lengths)
    with pytest.raises(ValueError):
        halting_loss(good, torch.tensor([0, 4]))
    with pytest.raises(ValueError):
        halting_loss(good[0], lengths)


def test_halt_steps_picks_the_first_crossing():
    probabilities = torch.tensor([[0.1, 0.9, 0.2], [0.1, 0.2, 0.3]])
    assert halt_steps(probabilities, threshold=0.5) == [2, 3]
    assert halt_steps(probabilities, threshold=0.95) == [3, 3]
    assert halt_steps(probabilities, threshold=0.05) == [1, 1]


def test_halt_steps_rejects_bad_input():
    with pytest.raises(ValueError):
        halt_steps(torch.randn(3))
    with pytest.raises(ValueError):
        halt_steps(torch.randn(2, 3), threshold=1.5)


def test_save_and_load_jepa_round_trip(tmp_path):
    encoder = StepEncoder(16, slots=2, heads=4)
    path = save_jepa(tmp_path / "model.pt", encoder, {"depth": 4})
    restored = StepEncoder(16, slots=2, heads=4)
    assert load_jepa(path, restored) == {"depth": 4}
    for left, right in zip(encoder.state_dict().values(),
                          restored.state_dict().values()):
        assert torch.equal(left, right)
    plain = save_jepa(tmp_path / "plain.pt", encoder)
    assert load_jepa(plain, restored) == {}


def test_excitation_scores_isotropic_high_and_collapsed_low():
    torch.manual_seed(3)
    gaussian = torch.randn(1000, 8)
    collapsed = torch.ones(50, 8)
    assert float(excitation(gaussian)) > 0.9
    assert float(excitation(collapsed)) < 0.05
    assert float(excitation(gaussian, gamma=2.0)) <= 1.0


def test_transmission_reads_shared_variation_and_ignores_rescaling():
    torch.manual_seed(4)
    hidden = torch.randn(200, 8)
    assert float(transmission(hidden, hidden, ridge=1e-3)) > 0.95
    assert float(transmission(hidden, torch.randn(200, 8))) < 0.2
    scaled = float(transmission(hidden * 50.0, hidden))
    base = float(transmission(hidden, hidden))
    assert abs(scaled - base) < 1e-3


def test_sadl_supply_is_zero_when_supply_meets_demand():
    torch.manual_seed(5)
    embeddings = torch.randn(200, 8)
    loss = sadl_supply(embeddings, embeddings, demand_reg=0.5,
                       demand_zero=1.0)
    assert float(loss) < 1e-4


def test_sadl_supply_penalizes_a_near_collapsed_encoder_with_gradient():
    torch.manual_seed(6)
    near = (torch.ones(80, 8)
            + 0.01 * torch.randn(80, 8)).requires_grad_(True)
    loss = sadl_supply(near, torch.randn(80, 8), demand_reg=0.2,
                       demand_zero=1.0)
    assert float(loss.detach()) > 0.1
    loss.backward()
    assert near.grad is not None and torch.isfinite(near.grad).all()
    assert float(near.grad.norm()) > 0


def test_collapse_metrics_separate_healthy_and_collapsed_batches():
    torch.manual_seed(7)
    healthy = collapse_metrics(torch.randn(1000, 8))
    collapsed = collapse_metrics(torch.ones(100, 8))
    assert healthy["energy_fraction"] > 8e-1
    assert healthy["effective_rank"] > 6.0
    assert abs(healthy["mean_cosine"]) < 0.2
    assert collapsed["energy_fraction"] < 0.05
    assert collapsed["effective_rank"] < 1.0
    assert collapsed["mean_cosine"] > 0.99


"""Hidden tests for jepa.ema_update parameter validation."""

import pytest
import torch
from torch import nn

from atomzero.jepa import ema_update


def _zero(module):
    with torch.no_grad():
        for parameter in module.parameters():
            parameter.zero_()


def test_ema_update_rejects_extra_target_parameters():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4, bias=False)
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)


def test_ema_update_rejects_extra_source_parameters():
    target = nn.Linear(4, 4, bias=False)
    source = nn.Linear(4, 4)
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)


def test_ema_update_rejects_shape_mismatch_before_mutating():
    target = nn.Sequential(nn.Linear(4, 4), nn.Linear(4, 4))
    source = nn.Sequential(nn.Linear(4, 4), nn.Linear(4, 2))
    _zero(target)
    before = [parameter.detach().clone() for parameter in target.parameters()]
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)
    for old, new in zip(before, target.parameters()):
        assert torch.equal(old, new.detach())


def test_control_matching_modules_still_update():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    _zero(target)
    ema_update(target, source, decay=0.5)
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        assert torch.allclose(
            target_param, source_param.detach() * 0.5)


def test_control_decay_zero_and_one_boundaries():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    _zero(target)
    ema_update(target, source, decay=1.0)
    assert all(not bool(torch.any(p != 0)) for p in target.parameters())
    ema_update(target, source, decay=0.0)
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        assert torch.allclose(target_param, source_param.detach())


def test_control_invalid_decay_still_rejected():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    for decay in (-0.1, 1.1, float("nan")):
        with pytest.raises(ValueError):
            ema_update(target, source, decay=decay)
