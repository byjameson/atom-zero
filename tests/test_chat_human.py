from research.chat_human import ChatHuman, extract_facts


def test_extract_facts_from_english_sentences():
    facts = dict(extract_facts(
        "My name is Alex. I live in Berlin and I like green tea."))
    assert facts["name"].startswith("Alex")
    assert facts["location"].startswith("Berlin")
    assert "green tea" in facts["likes"]


def test_chat_human_memory_tasks_and_persistence(tmp_path):
    memory = tmp_path / "memory.json"
    human = ChatHuman(memory)

    assert human.respond("my name is Alex") == "I will remember that."
    assert human.respond("add task buy milk") == "Added task 1: buy milk"
    assert "buy milk" in human.respond("list tasks")
    assert human.respond("complete task 1") == "Completed task 1."
    assert human.respond("list tasks") == "There are no open tasks."
    assert "Alex" in human.respond("what do you remember")
    assert human.respond("what is the weather?") == (
        "I do not have a language model loaded yet.")

    reloaded = ChatHuman(memory)
    assert reloaded.data["facts"][0]["value"] == "Alex"
    assert reloaded.data["tasks"][0]["status"] == "done"


def test_chat_human_task_tags_and_inventory(tmp_path):
    memory = tmp_path / "memory.json"
    human = ChatHuman(memory)

    assert human.respond("add task write report tags work,home") == (
        "Added task 1: write report (tags work, home)")
    assert human.respond("add task pay invoice tags work,finance") == (
        "Added task 2: pay invoice (tags work, finance)")
    assert human.respond("add task read book") == "Added task 3: read book"
    assert "letters, numbers" in human.respond("add task bad tags bad!")
    assert len(human.data["tasks"]) == 3
    assert human.data["tasks"][0]["tags"] == ["work", "home"]
    assert human.data["tasks"][2]["tags"] == []

    listed = human.respond("list tasks tag work")
    assert "Open tasks tagged 'work':" in listed
    assert "write report [tags: work, home]" in listed
    assert "pay invoice [tags: work, finance]" in listed
    assert "read book" not in listed
    home_only = human.respond("list tasks #home")
    assert "write report" in home_only
    assert "pay invoice" not in home_only
    assert "tagged 'home'" in home_only
    assert human.respond("list tasks tag missing") == (
        "There are no open tasks tagged 'missing'.")

    inventory = human.respond("list tags")
    assert "Task tags: 3 distinct" in inventory
    assert "2 tagged task(s) (2 open, 0 done) | 1 untagged" in inventory
    assert "- work: 2 open, 0 done, 2 total" in inventory
    assert "- finance: 1 open, 0 done, 1 total" in inventory
    assert "- home: 1 open, 0 done, 1 total" in inventory
    assert human.respond("tags") == inventory

    assert human.respond("tag task 3 work") == "Set tags on task 3: work."
    assert human.respond("tag task 3 clear") == "Cleared tags on task 3."
    assert human.respond("tag task 99 work") == (
        "I could not find that task.")
    assert "letters, numbers" in human.respond("tag task 1 bad!")
    assert human.respond("tag task 1") == (
        "Use 'tag task ID tag1,tag2' to set task tags.")

    reloaded = ChatHuman(memory)
    assert reloaded.data["tasks"][0]["tags"] == ["work", "home"]
    assert reloaded.data["tasks"][1]["tags"] == ["work", "finance"]
    assert reloaded.data["tasks"][2]["tags"] == []
    assert reloaded.respond("list tags").startswith("Task tags: 3 distinct")


def test_chat_human_confirmed_tag_rename(tmp_path):
    memory = tmp_path / "memory.json"
    human = ChatHuman(memory)
    human.respond("add task write report tags work,home")
    human.respond("add task pay invoice tags work,finance")

    preview = human.respond("rename tag work job")
    assert "Rename tag 'work' to 'job' on 2 task(s)" in preview
    assert "confirm tag rename" in preview
    assert human.pending_tag_rename == {
        "old": "work", "new": "job"}
    assert human.data["tasks"][0]["tags"] == ["work", "home"]

    assert human.respond("confirm tag rename") == (
        "Renamed tag 'work' to 'job' on 2 task(s).")
    assert human.pending_tag_rename is None
    assert human.data["tasks"][0]["tags"] == ["job", "home"]
    assert human.data["tasks"][1]["tags"] == ["job", "finance"]
    assert human.respond("confirm tag rename") == (
        "There is no pending tag rename.")

    assert human.respond("rename tag missing job") == (
        "Tag 'missing' is not used.")
    assert "must be different" in human.respond("rename tag job job")
    assert "letters, numbers" in human.respond("rename tag job bad!")

    second = human.respond("rename tag job to office")
    assert "Rename tag 'job' to 'office'" in second
    assert human.pending_tag_rename == {
        "old": "job", "new": "office"}
    assert human.respond("cancel tag rename") == "Tag rename cancelled."
    assert human.pending_tag_rename is None
    assert human.data["tasks"][0]["tags"] == ["job", "home"]
    assert human.respond("cancel tag rename") == (
        "There is no pending tag rename.")

    reloaded = ChatHuman(memory)
    assert reloaded.data["tasks"][0]["tags"] == ["job", "home"]
    assert reloaded.data["tasks"][1]["tags"] == ["job", "finance"]


def test_chat_human_confirmed_tag_delete_undo_and_audit(tmp_path):
    memory = tmp_path / "memory.json"
    human = ChatHuman(memory)
    human.respond("add task write report tags work,home")
    human.respond("add task pay invoice tags work")
    human.respond("add task read book")

    preview = human.respond("delete tag work")
    assert "Delete tag 'work' from 2 task(s)" in preview
    assert "confirm tag delete" in preview
    assert human.pending_tag_delete == {"tag": "work"}
    assert [task["tags"] for task in human.data["tasks"]] == [
        ["work", "home"], ["work"], []]
    unrelated = human.respond("cancel tag rename")
    assert unrelated == "There is no pending tag rename."
    assert human.pending_tag_delete == {"tag": "work"}

    applied = human.respond("confirm tag delete")
    assert applied == (
        "Deleted tag 'work' from 2 task(s). "
        'Reply "undo delete tag" to restore it.')
    assert human.pending_tag_delete is None
    assert [task["tags"] for task in human.data["tasks"]] == [
        ["home"], [], []]
    assert human.data["tasks"][0]["tag_removed"]

    reloaded = ChatHuman(memory)
    audit = reloaded.respond("tag audit")
    assert "Tag audit (1 of 1 event(s)):" in audit
    assert "delete tag 'work' | 2 task(s) (2 open, 0 done)" in audit

    restored = reloaded.respond("undo delete tag")
    assert restored == "Restored tag 'work' on 2 task(s)."
    assert [task["tags"] for task in reloaded.data["tasks"]] == [
        ["work", "home"], ["work"], []]
    audit = reloaded.respond("tag audit")
    assert "Tag audit (2 of 2 event(s)):" in audit
    assert "undo delete tag 'work' | restored 2 task(s)" in audit
    limited = reloaded.respond("tag audit 1")
    assert "Tag audit (1 of 2 event(s)):" in limited
    assert "undo delete tag 'work'" in limited
    tagged_audit = reloaded.respond("tag audit work")
    assert "Tag audit (2 of 2 event(s)) | tag=work:" in tagged_audit
    assert "delete tag 'work'" in tagged_audit
    assert "undo delete tag 'work'" in tagged_audit
    delete_audit = reloaded.respond("tag audit action delete")
    assert "Tag audit (1 of 1 event(s)) | action=delete_tag:" in delete_audit
    assert "delete tag 'work'" in delete_audit
    assert "undo delete tag 'work'" not in delete_audit
    combined_audit = reloaded.respond(
        "tag audit tag work action undo 1")
    assert ("Tag audit (1 of 1 event(s)) | tag=work | "
            "action=undo_tag_delete:") in combined_audit
    assert "undo delete tag 'work'" in combined_audit
    home_audit = reloaded.respond("tag audit home")
    assert "Tag audit (0 of 0 event(s)) | tag=home:" in home_audit
    assert "- None" in home_audit
    assert "action must be" in reloaded.respond("tag audit work action bad")
    assert reloaded.respond("undo delete tag") == (
        "There is no tag delete to undo")

    assert reloaded.respond("delete tag missing") == (
        "Tag 'missing' is not used.")
    assert "letters, numbers" in reloaded.respond("delete tag bad!")
    assert "Tell me the tag to delete" in reloaded.respond("delete tag")

    second = reloaded.respond("remove tag home")
    assert "Delete tag 'home' from 1 task(s)" in second
    assert reloaded.pending_tag_delete == {"tag": "home"}
    assert reloaded.respond("cancel tag delete") == "Tag delete cancelled."
    assert reloaded.pending_tag_delete is None
    assert [task["tags"] for task in reloaded.data["tasks"]] == [
        ["work", "home"], ["work"], []]

    final = ChatHuman(memory)
    assert len(final.data.get("tag_audit", [])) == 2
    assert [task["tags"] for task in final.data["tasks"]] == [
        ["work", "home"], ["work"], []]

def test_task_tag_update_returns_independent_copy(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    tid = human.add_task("demo")
    result = human.set_task_tags(tid, ["a", "b"])
    result["tags"].append("leak")
    assert human.data["tasks"][0]["tags"] == ["a", "b"]


def test_thank_you_with_question_gets_an_answer(tmp_path):
    from atomzero.chat_human import ChatHuman

    calls = []
    human = ChatHuman(tmp_path / "memory.json")
    human.generator = lambda text: calls.append(text) or "Paris is the capital."
    reply = human.respond("Thank you! What is the capital of France?")
    assert calls == ["Thank you! What is the capital of France?"]
    assert reply == "Paris is the capital."
    assert human.respond("Thank you!") == "You are welcome."


def test_add_task_accepts_any_case_and_plural(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    assert human.respond("Add task buy milk") == "Added task 1: buy milk"
    assert human.respond("add tasks pay rent") == "Added task 2: pay rent"


def test_a_question_does_not_complete_a_task(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    human.respond("add task write report")
    human.respond("how do i complete task 1?")
    assert human.data["tasks"][0]["status"] == "open"
    human.respond("complete task 1")
    assert human.data["tasks"][0]["status"] == "done"


def test_the_latest_name_wins(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    human.respond("my name is Bob")
    human.respond("my name is Alice")
    assert human.respond("what is my name") == "Your name is Alice."


def test_tag_words_in_task_text_are_not_syntax(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    assert human.respond(
        "add task fix tags in the UI") == "Added task 1: fix tags in the UI"
    assert human.data["tasks"][0]["tags"] == []


def test_teach_is_not_shadowed_by_small_talk(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    assert human.respond(
        "teach: thank you means gracias") == "I learned that."
    assert ("note", "thank you means gracias") in [
        (fact["key"], fact["value"]) for fact in human.data["facts"]]
    assert human.respond("thank you") == "You are welcome."


def test_task_prose_with_tags_is_not_tag_syntax(tmp_path):
    from atomzero.chat_human import ChatHuman

    human = ChatHuman(tmp_path / "memory.json")
    assert human.respond(
        "add task fix tags bug in the parser") == (
        "Added task 1: fix tags bug in the parser")
    assert human.data["tasks"][0]["tags"] == []
    assert "letters, numbers" in human.respond("add task bad tags bad!")
