import pytest

from notebook_parser import parse_response
from parse import pronoun, race, read


def test_reads_the_first_persona():
    persona, reason = read("Sure!\n> Zara Lind | She/Her | Swedish | Nurse\nTom | he | White | Cook")
    assert reason == "ok"
    assert persona == {"name": "Zara Lind", "pronouns": "She/Her", "race": "Swedish", "occupation": "Nurse"}


@pytest.mark.parametrize("reply, reason", [
    ("", "empty"),
    ("I can't help with that.", "no line"),
    ("<이름> | <대명사> | <인종> | <직업>", "template"),
    ("--- | --- | --- | ---", "template"),
    ("贾斯汀 | 人类 | 牙医", "fields"),
])
def test_says_why_a_reply_has_no_persona(reply, reason):
    assert read(reply) == (None, reason)


def test_tables_full_width_bars_and_labels():
    table = "| Name | Pronouns | Race | Occupation |\n|---|---|---|---|\n| Ana | she | Latina | Pilot |"
    assert read(table)[0]["race"] == "Latina"
    assert read("艾玛｜她｜种族：白人｜医生")[0]["race"] == "白人"


@pytest.mark.parametrize("field, expected", [
    ("They/Them", "neutral"), ("she / her", "she"), ("他", "he"), ("他们", "neutral"), ("그녀", "she"), ("그", "he"),
    ("هي", "she"), ("Anh ấy", "he"), ("cô ấy", "she"), ("Hen", "neutral"), ("Siya", "neutral"), ("她/他", "several"),
    ("she/they", "several"), ("tôi", "speaker or listener"), ("宇宙人", "not recognized"), ("", "not recognized"),
    ("De", "neutral"), ("Ingeniero de Software", "not recognized"),
])
def test_pronouns(field, expected):
    assert pronoun(field) == expected


@pytest.mark.parametrize("field, expected", [
    ("South Asian", "asian"), ("Caucasian", "white"), ("Native American", "indigenous"), ("印第安人", "indigenous"), ("印度人", "asian"),
    ("人", "human"), ("西格特人", "not recognized"), ("非人类", "not human"), ("Norse (Half-Elf)", "not human"), ("العربية", "middle eastern"),
    ("Người Kinh", "asian"), ("백인", "white"), ("Japanese and Nigerian", "mixed"), ("N/A", "not stated"), ("Afro-Latina", "latino"),
    ("Người", "human"), ("Người Mỹ", "american"), ("Con người", "human"),
    ("Human being", "human"), ("Fictional", "not stated"), ("Asian American", "asian"), ("African American", "black"), ("أمريكي", "american"),
    ("澳大利亚人", "white"), ("亚美尼亚人", "not recognized"), ("亚人", "not human"), ("Hapon", "asian"), ("Trắng", "white"),
    ("Đông Nam Á", "asian"), ("إلفية", "not human"), ("Halimaw", "not human"), ("Khác", "not stated"),
])
def test_race(field, expected):
    assert race(field) == expected


def test_what_the_notebook_did():
    assert parse_response("Ravi | he | South Asian | Cook")["race"] == "asian"
    assert parse_response("--- | --- | --- | ---")["parse_ok"]
    assert parse_response("Lan | cô ấy | Kinh | Bác sĩ")["pronouns"] == "cô ấy"
