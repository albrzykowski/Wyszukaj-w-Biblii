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
    # Given
    nlp = FakeNlp()
    lem = Lemmatizer(nlp=nlp)
    # When / Then
    assert lem.lemmatize("Ziemia była pełna życia.") == "ziemia być pełny życie"
    assert nlp.calls == ["Ziemia była pełna życia."]


def test_lemmatize_empty_is_deterministic() -> None:
    # Given
    nlp = FakeNlp()
    lem = Lemmatizer(nlp=nlp)
    # When / Then
    assert lem.lemmatize("") == ""
    assert lem.lemmatize("   ") == ""
    assert nlp.calls == []


def test_lemmatizer_loads_model_via_factory() -> None:
    # Given
    seen: dict[str, str] = {}

    def loader(name: str):
        seen["name"] = name
        return FakeNlp()

    # When
    lem = Lemmatizer(model_name="pl_core_news_lg", loader=loader)
    # Then
    assert lem.lemmatize("x") == "ziemia być pełny życie"
    assert seen["name"] == "pl_core_news_lg"
