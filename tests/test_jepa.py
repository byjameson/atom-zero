import pytest
import torch

from atomzero.jepa import (
    LatentPredictor, StepEncoder, ema_update, jepa_loss, random_directions,
    sigreg)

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
