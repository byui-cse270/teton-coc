import sys
import runpy
import pytest
import json
from build_sentences import (get_seven_letter_word, parse_json_from_file, choose_sentence_structure,
                              get_pronoun, get_article, get_word, fix_agreement, build_sentence, structures,
                              main)

LETTERS = "abcdefghijklmnopqrstuvwxyz"


@pytest.fixture
def word_lists():
    """Word lists with 26 entries each, so every letter A-Z has a word."""
    return {
        "adjectives": ["adj" + c for c in LETTERS],
        "nouns": ["noun" + c for c in LETTERS],
        "verbs": ["verb" + c for c in LETTERS],
        "adverbs": ["adv" + c for c in LETTERS],
        "prepositions": ["prep" + c for c in LETTERS],
    }


def letters_needed(structure):
    """Count how many seed-word letters a structure uses (ART and PRO use none)."""
    return sum(1 for part in structure if part not in ("ART", "PRO"))


# ---------------------------------------------------------------------------
# get_seven_letter_word
# ---------------------------------------------------------------------------

def test_get_seven_letter_word(monkeypatch):
    # Arrange
    monkeypatch.setattr("builtins.input", lambda prompt="": "balance")
    # Act
    result = get_seven_letter_word()
    # Assert
    assert result == "BALANCE"


@pytest.mark.parametrize("typed, expected", [
    ("ABCDEFG", "ABCDEFG"),                  # exactly 7 letters (boundary)
    ("Extraordinary", "EXTRAORDINARY"),      # longer than 7
    ("MiXeDcAsE", "MIXEDCASE"),              # mixed case is uppercased
])
def test_get_seven_letter_word_valid_lengths(monkeypatch, typed, expected):
    monkeypatch.setattr("builtins.input", lambda prompt="": typed)
    assert get_seven_letter_word() == expected


@pytest.mark.parametrize("typed", ["", "a", "sixsix"])   # "sixsix" is 6 letters (boundary)
def test_get_seven_letter_word_too_short(monkeypatch, typed):
    monkeypatch.setattr("builtins.input", lambda prompt="": typed)
    with pytest.raises(ValueError):
        get_seven_letter_word()


# ---------------------------------------------------------------------------
# parse_json_from_file
# ---------------------------------------------------------------------------

def test_parse_json_from_file(tmp_path):
    # Arrange
    expected = {"nouns": ["apple", "bear"], "verbs": ["run", "jump"]}
    file_path = tmp_path / "word_lists.json"
    file_path.write_text(json.dumps(expected))
    # Act
    result = parse_json_from_file(str(file_path))
    # Assert
    assert result == expected


def test_parse_json_from_file_empty_object(tmp_path):
    file_path = tmp_path / "empty.json"
    file_path.write_text("{}")
    assert parse_json_from_file(str(file_path)) == {}


def test_parse_json_from_file_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        parse_json_from_file(str(tmp_path / "does_not_exist.json"))


@pytest.mark.parametrize("contents", ["", "{not valid json", '{"nouns": ["apple",]}'])
def test_parse_json_from_file_invalid_json(tmp_path, contents):
    file_path = tmp_path / "bad.json"
    file_path.write_text(contents)
    with pytest.raises(json.JSONDecodeError):
        parse_json_from_file(str(file_path))


# ---------------------------------------------------------------------------
# choose_sentence_structure
# ---------------------------------------------------------------------------

def test_choose_sentence_structure():
    # Act
    result = choose_sentence_structure()
    # Assert
    assert result in structures


def test_choose_sentence_structure_uses_random_choice(monkeypatch):
    # Arrange: force random.choice to pick the last item
    monkeypatch.setattr("build_sentences.random.choice", lambda items: items[-1])
    # Act / Assert
    assert choose_sentence_structure() == structures[-1]


def test_choose_sentence_structure_always_valid():
    valid_parts = {"ART", "ADJ", "NOUN", "ADV", "VERB", "PREP", "PRO"}
    for _ in range(50):
        assert set(choose_sentence_structure()) <= valid_parts


# ---------------------------------------------------------------------------
# get_pronoun
# ---------------------------------------------------------------------------

def test_get_pronoun():
    # Act
    result = get_pronoun()
    # Assert
    assert result in ["he", "she", "they", "I", "we"]


def test_get_pronoun_uses_random_choice(monkeypatch):
    monkeypatch.setattr("build_sentences.random.choice", lambda items: items[0])
    assert get_pronoun() == "he"


def test_get_pronoun_always_valid():
    for _ in range(50):
        assert get_pronoun() in ["he", "she", "they", "I", "we"]


# ---------------------------------------------------------------------------
# get_article
# ---------------------------------------------------------------------------

def test_get_article():
    # Act
    result = get_article()
    # Assert
    assert result in ["a", "the"]


def test_get_article_uses_random_choice(monkeypatch):
    monkeypatch.setattr("build_sentences.random.choice", lambda items: items[-1])
    assert get_article() == "the"


def test_get_article_always_valid():
    for _ in range(50):
        assert get_article() in ["a", "the"]


# ---------------------------------------------------------------------------
# get_word
# ---------------------------------------------------------------------------

def test_get_word():
    # Arrange
    words = ["w" + c for c in LETTERS]
    # Act / Assert: A=0, B=1, C=2, ...
    assert get_word("A", words) == "wa"
    assert get_word("B", words) == "wb"
    assert get_word("M", words) == "wm"


def test_get_word_first_and_last_letters():
    words = ["w" + c for c in LETTERS]
    assert get_word("A", words) == words[0]     # lower boundary
    assert get_word("Z", words) == words[25]    # upper boundary


@pytest.mark.parametrize("letter", ["[", "a", "z"])   # just past Z, and lowercase letters
def test_get_word_letter_outside_a_to_z(letter):
    words = ["w" + c for c in LETTERS]
    with pytest.raises(IndexError):
        get_word(letter, words)


def test_get_word_list_too_short():
    with pytest.raises(IndexError):
        get_word("Z", ["only", "three", "words"])


# ---------------------------------------------------------------------------
# fix_agreement
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("pronoun", ["he", "she"])
def test_fix_agreement(pronoun):
    # Arrange
    sentence = [pronoun, "quickly", "run", "a", "big", "dog", "near", "the", "tall", "tree"]
    # Act
    fix_agreement(sentence)
    # Assert: rule 1 adds an s to the verb two words after he/she
    assert sentence == [pronoun, "quickly", "runs", "a", "big", "dog", "near", "the", "tall", "tree"]


@pytest.mark.parametrize("pronoun", ["they", "I", "we"])
def test_fix_agreement_other_pronouns_unchanged(pronoun):
    sentence = [pronoun, "quickly", "run", "a", "big", "dog", "near", "the", "tall", "tree"]
    fix_agreement(sentence)
    assert sentence[2] == "run"


def test_fix_agreement_a_becomes_an_before_vowel_noun():
    # Arrange: structure ART ADJ NOUN ADV VERB PREP ART ADJ NOUN
    sentence = ["a", "red", "owl", "quickly", "fly", "near", "a", "old", "tree"]
    # Act
    fix_agreement(sentence)
    # Assert: rule 2 changes only the article whose noun starts with a vowel
    assert sentence == ["an", "red", "owl", "quickly", "fly", "near", "a", "old", "tree"]


def test_fix_agreement_a_stays_a_before_consonant_noun():
    sentence = ["a", "red", "fox", "quickly", "jump", "near", "a", "old", "tree"]
    fix_agreement(sentence)
    assert sentence[0] == "a" and sentence[6] == "a"


def test_fix_agreement_the_at_start_adds_s_to_verb():
    # Arrange
    sentence = ["the", "red", "fox", "quickly", "jump", "near", "the", "old", "tree"]
    # Act
    fix_agreement(sentence)
    # Assert: rule 3 adds an s to the verb four words later, but not for a later "the"
    assert sentence == ["the", "red", "fox", "quickly", "jumps", "near", "the", "old", "tree"]


def test_fix_agreement_the_not_at_start_changes_nothing():
    sentence = ["they", "quickly", "run", "the", "red", "fox", "near", "the", "old", "tree"]
    original = list(sentence)
    fix_agreement(sentence)
    assert sentence == original


def test_fix_agreement_mutates_in_place_and_returns_none():
    sentence = ["he", "quickly", "run", "a", "big", "dog", "near", "the", "tall", "tree"]
    same_list = sentence
    result = fix_agreement(sentence)
    assert result is None
    assert same_list is sentence and sentence[2] == "runs"


def test_fix_agreement_empty_sentence():
    sentence = []
    fix_agreement(sentence)
    assert sentence == []


@pytest.mark.parametrize("sentence", [["he"], ["she", "quickly"], ["a"], ["a", "red"]])
def test_fix_agreement_sentence_too_short(sentence):
    # The rules look two words ahead, so a sentence that ends too soon raises IndexError.
    with pytest.raises(IndexError):
        fix_agreement(sentence)


# ---------------------------------------------------------------------------
# build_sentence
# ---------------------------------------------------------------------------

def test_build_sentence(monkeypatch, word_lists):
    # Arrange: structure PRO ADV VERB ART ADJ NOUN PREP ART ADJ NOUN, with fixed random words
    monkeypatch.setattr("build_sentences.get_pronoun", lambda: "they")
    monkeypatch.setattr("build_sentences.get_article", lambda: "the")
    structure = structures[3]
    # Act: each letter of the seed picks the matching word (A=first, B=second, ...)
    result = build_sentence("ABCDEFG", structure, word_lists)
    # Assert
    assert result == "They adva verbb the adjc nound prepe the adjf noung"


def test_build_sentence_applies_he_agreement(monkeypatch, word_lists):
    monkeypatch.setattr("build_sentences.get_pronoun", lambda: "he")
    monkeypatch.setattr("build_sentences.get_article", lambda: "the")
    result = build_sentence("ABCDEFG", structures[3], word_lists)
    assert result == "He adva verbbs the adjc nound prepe the adjf noung"


def test_build_sentence_applies_a_to_an(monkeypatch, word_lists):
    # Arrange: make the noun for letter B start with a vowel
    word_lists["nouns"][1] = "owl"
    monkeypatch.setattr("build_sentences.get_article", lambda: "a")
    # Act: structure ART ADJ NOUN ADV VERB PREP ART ADJ NOUN
    result = build_sentence("ABCDEFG", structures[0], word_lists)
    # Assert: first article becomes "an"; second noun is "noung", so it stays "a"
    assert result == "An adja owl advc verbd prepe a adjf noung"


def test_build_sentence_the_at_start_adds_s(monkeypatch, word_lists):
    monkeypatch.setattr("build_sentences.get_article", lambda: "the")
    result = build_sentence("ABCDEFG", structures[0], word_lists)
    assert result == "The adja nounb advc verbds prepe the adjf noung"


def test_build_sentence_starts_with_capital_letter(monkeypatch, word_lists):
    monkeypatch.setattr("build_sentences.get_pronoun", lambda: "we")
    result = build_sentence("ABCDEFG", structures[3], word_lists)
    assert result[0].isupper() and result[1:] == result[1:].lower()


def test_build_sentence_seed_word_too_short(word_lists):
    with pytest.raises(IndexError):
        build_sentence("ABC", structures[0], word_lists)


def test_build_sentence_missing_word_list():
    with pytest.raises(KeyError):
        build_sentence("ABCDEFG", structures[0], {"nouns": ["x"] * 26})


def _structure_param(structure):
    """Structures that need more than 7 letters are expected to fail with a 7-letter word."""
    if letters_needed(structure) > 7:
        return pytest.param(structure, marks=pytest.mark.xfail(
            strict=True, raises=IndexError,
            reason="this structure uses more than 7 seed letters, but main() accepts 7-letter words"))
    return structure


@pytest.mark.parametrize("structure", [_structure_param(s) for s in structures])
def test_build_sentence_every_structure_works_with_seven_letter_word(structure, word_lists):
    # main() accepts any word with at least 7 letters, so every structure should work with exactly 7
    result = build_sentence("ABCDEFG", structure, word_lists)
    assert isinstance(result, str) and result != ""


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

@pytest.fixture
def main_setup(monkeypatch, tmp_path, word_lists):
    """Run in a folder holding a word_lists.json, type the word ABCDEFG, and make random.choice
    always pick the first item (the first structure, the article "a", and the pronoun "he")."""
    (tmp_path / "word_lists.json").write_text(json.dumps(word_lists))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("builtins.input", lambda prompt="": "ABCDEFG")
    monkeypatch.setattr("build_sentences.random.choice", lambda items: items[0])


def test_main(main_setup, capsys):
    # Act
    main()
    # Assert: main prints the finished sentence
    assert capsys.readouterr().out.strip() == "A adja nounb advc verbd prepe a adjf noung"


def test_main_runs_when_executed_as_a_script(main_setup, capsys):
    # Act: run the file the way "python build_sentences.py" does, so the __main__ check is covered
    runpy.run_module("build_sentences", run_name="__main__")
    # Assert
    assert capsys.readouterr().out.strip() == "A adja nounb advc verbd prepe a adjf noung"


def test_main_word_too_short(main_setup, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt="": "short")
    with pytest.raises(ValueError):
        main()


def test_main_missing_word_list_file(main_setup, tmp_path):
    (tmp_path / "word_lists.json").unlink()
    with pytest.raises(FileNotFoundError):
        main()


# ---------------------------------------------------------------------------
# Run the tests and confirm whether they passed or failed
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # -v prints PASSED or FAILED next to every test; -rx explains expected failures
    exit_code = pytest.main([__file__, "-v", "-rx"])

    print()
    if exit_code == 0:
        print("RESULT: ALL TESTS PASSED")
    else:
        print("RESULT: SOME TESTS FAILED (see the FAILED lines above)")
    sys.exit(int(exit_code))