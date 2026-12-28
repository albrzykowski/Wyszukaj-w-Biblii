from __future__ import annotations

from collections.abc import Callable
from typing import Any

MODEL_NAME = "pl_core_news_lg"


def _default_loader(model_name: str) -> Any:
    import spacy

    return spacy.load(model_name)


class Lemmatizer:
    def __init__(
        self,
        nlp: Any | None = None,
        *,
        model_name: str = MODEL_NAME,
        loader: Callable[[str], Any] = _default_loader,
    ) -> None:
        self._nlp = nlp
        self._model_name = model_name
        self._loader = loader

    def _get_nlp(self) -> Any:
        if self._nlp is None:
            self._nlp = self._loader(self._model_name)
        return self._nlp

    def lemmatize(self, text: str) -> str:
        if not text or not text.strip():
            return ""
        doc = self._get_nlp()(text)
        return " ".join(tok.lemma_ for tok in doc).strip()
