from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

MODEL_NAME = "pl_core_news_lg"
# Volume variant (ADR-15 analog): the model lives in a mounted cache volume,
# NOT in the image — builds stay fast (no 573 MB layer); both services share
# one copy. SPACY_MODEL_PATH points at the unpacked model directory.
MODEL_PATH_ENV = "SPACY_MODEL_PATH"


def _default_loader(model_name: str) -> Any:
    import spacy

    path = os.environ.get(MODEL_PATH_ENV)
    if path and Path(path).exists():
        # Load from the mounted volume when present (init once, share forever).
        return spacy.load(path)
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
