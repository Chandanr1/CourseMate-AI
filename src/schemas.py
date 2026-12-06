"""Pydantic contracts for model-generated, evidence-linked text."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1800)]
EvidenceID = Annotated[str, StringConstraints(pattern=r"^E[1-9][0-9]*$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Cited(StrictModel):
    evidence_ids: list[EvidenceID] = Field(min_length=1, max_length=8)


class Claim(Cited):
    text: Text


class Answer(StrictModel):
    status: Literal["answered", "insufficient"]
    claims: list[Claim] = Field(max_length=12)

    @model_validator(mode="after")
    def check_status(self):
        if (self.status == "answered") != bool(self.claims):
            raise ValueError("Answered requires claims. Insufficient requires an empty claims list.")
        return self


class Summary(StrictModel):
    points: list[Claim] = Field(min_length=1, max_length=12)


def normalize(text: str) -> str:
    return "".join(char for char in text.casefold() if char.isalnum())


class QuizItem(Cited):
    question: Text
    options: list[Text] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation: Text

    @model_validator(mode="after")
    def distinct_options(self):
        options = {normalize(option) for option in self.options}
        if len(options) != 4 or "" in options:
            raise ValueError("Four distinct, meaningful options are required.")
        return self


class Card(Cited):
    front: Text
    back: Text


class VivaItem(Cited):
    question: Text
    answer: Text


class Quiz(StrictModel):
    items: list[QuizItem] = Field(max_length=12)


class Flashcards(StrictModel):
    items: list[Card] = Field(max_length=12)


class Viva(StrictModel):
    items: list[VivaItem] = Field(max_length=12)
