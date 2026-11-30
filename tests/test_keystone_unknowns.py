from annalyseos.retrieval import Retriever


def test_keystone_says_i_dont_know_for_unknown_personal_questions():
    r = Retriever()
    for q in ["What is Annalyse's favorite pizza topping?", "What was Annalyse's GPA last spring?"]:
        assert r.search(q) == [], q
    assert r.search("Did Annalyse pass the SAS A00-215 certification?")
