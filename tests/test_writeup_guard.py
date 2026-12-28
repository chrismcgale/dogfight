"""The tournaments change the tracked writeup only with --update-writeup."""
import pytest

from pursuit_evasion.eval import evaluate, games

WRITEUP_TEXT = """# Writeup

<!-- RESULTS:AUTOFILL -->

old results table

### Kept subsection

## Next section

<!-- GAMES:AUTOFILL -->

old games table

### Kept games note

## Last section
"""

TOURNAMENTS = [(games, ["--games", "assault"], "games_tables.md"),
               (evaluate, [], "results_tables.md")]


@pytest.mark.parametrize("module, extra, table_file", TOURNAMENTS)
def test_writeup_changes_only_with_the_flag(tmp_path, monkeypatch, module, extra, table_file):
    monkeypatch.chdir(tmp_path)
    writeup = tmp_path / "writeup" / "when-each-wins.md"
    writeup.parent.mkdir()
    writeup.write_text(WRITEUP_TEXT)
    # an empty model directory leaves only the scripted controller, so this is quick
    argv = ["--models", "no-models", "--episodes", "1", "--out", "out", *extra]

    module.main(argv)
    assert writeup.read_text() == WRITEUP_TEXT
    assert "`scripted`" in (tmp_path / "out" / table_file).read_text()

    module.main([*argv, "--update-writeup"])
    assert writeup.read_text() != WRITEUP_TEXT
    assert "`scripted`" in writeup.read_text()
    for heading in ("### Kept subsection", "## Next section", "## Last section"):
        assert heading in writeup.read_text()
    assert "### Kept games note" in writeup.read_text()
