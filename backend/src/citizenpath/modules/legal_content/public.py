from typing import Annotated, Literal, Protocol
from urllib.parse import urlsplit

from pydantic import AfterValidator

from citizenpath.content import Cited, Document, Locale, Ref, Text, Translation


def official(value: str) -> str:
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or url.netloc
        not in {"www.canada.ca", "laws-lois.justice.gc.ca", "ircc.canada.ca", "www.ircc.canada.ca"}
        or "\\" in value
        or any(c.isspace() for c in value)
    ):
        raise ValueError("Use an approved Canadian government HTTPS URL")
    return value


OfficialURL = Annotated[Text, AfterValidator(official)]


class Source(Document):
    kind: Literal["source"]
    url: OfficialURL
    authority: Translation
    title: Translation
    locator: Text
    legal_reference: Text | None = None

    def reference(self, locale: Locale) -> dict[str, object]:
        return {
            "key": self.key,
            "revision": self.revision,
            "title": self.title.read(locale),
            "authority": self.authority.read(locale),
            "url": self.url,
            "locator": self.locator,
            "legal_reference": self.legal_reference,
            "verified_on": self.verified_on,
            "effective_from": self.effective_from,
            "effective_until": self.effective_until,
            "review_due": self.review_due,
        }


class Rule(Cited):
    kind: Literal["rule"]
    legal_reference: Text
    statement: Translation


class ApprovedReferences(Protocol):
    async def resolve(self, ref: Ref, locale: Locale) -> dict[str, object] | None: ...
