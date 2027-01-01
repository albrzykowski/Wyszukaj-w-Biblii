from app.load.lemmatize import Lemmatizer


class FakeToken:
    def __init__(self, lemma_: str):
        self.lemma_ = lemma_


class FakeNlp:
    def __init__(self):
        self.calls: list[str] = []

    def __call__(self, text: str):
        self.calls.append(text)
        return [FakeToken("ziemia"), FakeToken("być"), FakeToken("pełny"), FakeToken("życie")]


def test_lemmatize_joins_lemmas() -> None:
    nlp = FakeNlp()
    lem = Lemmatizer(nlp=nlp)
    assert lem.lemmatize("Ziemia była pełna życia.") == "ziemia być pełny życie"
    assert nlp.calls == ["Ziemia była pełna życia."]


def test_lemmatize_empty_is_deterministic() -> None:
    nlp = FakeNlp()
    lem = Lemmatizer(nlp=nlp)
    assert lem.lemmatize("") == ""
    assert lem.lemmatize("   ") == ""
    assert nlp.calls == []


def test_lemmatizer_loads_model_via_factory() -> None:
    seen: dict[str, str] = {}

    def loader(name: str):
        seen["name"] = name
        return FakeNlp()

    lem = Lemmatizer(model_name="pl_core_news_lg", loader=loader)
    assert lem.lemmatize("x") == "ziemia być pełny życie"
    assert seen["name"] == "pl_core_news_lg"
