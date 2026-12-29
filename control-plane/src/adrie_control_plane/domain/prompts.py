"""Strict Prompt Lab contracts with a backend-owned stage registry.

Prompt text is bounded plain Unicode data. It is never executable content and
is never rendered as HTML anywhere in the product.
"""

from __future__ import annotations

from typing import Annotated, Literal, TypeAlias

from pydantic import Field, field_validator, model_validator

from adrie_control_plane.domain.models import OpaqueId, ProjectId, StrictModel

PromptStageId: TypeAlias = Literal[
    "narrative_plan",
    "visual_plan",
    "caption_copy",
    "story_assist",
    "narration_script",
    "style_script",
]
#: Style templates (spec 2026-11-10): one stage, its project binding kept per template (variant).
STYLE_STAGE: PromptStageId = "style_script"

PROMPT_LANGUAGE_PATTERN = r"^[a-z]{2}(?:-[A-Z]{2})?$"
PROMPT_TEXT_MAX_LENGTH = 12_000


def _validate_plain_text(value: str) -> str:
    if not value.strip():
        raise ValueError("prompt text must not be blank")
    return value


class PromptStageDefinition(StrictModel):
    stage_id: PromptStageId
    label: Annotated[str, Field(min_length=1, max_length=200)]
    status: Literal["draft_only", "proposal_ready"]
    #: The style template a `style_script` entry is for; none for every other stage.
    variant: OpaqueId | None = Field(default_factory=lambda: None, exclude_if=lambda v: v is None)


class PromptStarterDefinition(StrictModel):
    starter_id: OpaqueId
    label: Annotated[str, Field(min_length=1, max_length=200)]
    language: Annotated[str, Field(pattern=PROMPT_LANGUAGE_PATTERN)]
    body: Annotated[str, Field(min_length=1, max_length=12_000)]

    _validate_body = field_validator("body")(_validate_plain_text)


class PromptTemplateRevision(StrictModel):
    project_id: ProjectId
    template_id: OpaqueId
    revision: Annotated[int, Field(gt=0)]
    stage_id: PromptStageId
    language: Annotated[str, Field(pattern=PROMPT_LANGUAGE_PATTERN)]
    body: Annotated[str, Field(min_length=1, max_length=PROMPT_TEXT_MAX_LENGTH)]

    _validate_body = field_validator("body")(_validate_plain_text)


class ProjectPromptBinding(StrictModel):
    project_id: ProjectId
    stage_id: PromptStageId
    template_id: OpaqueId
    template_revision: Annotated[int, Field(gt=0)]
    project_override: Annotated[str | None, Field(max_length=PROMPT_TEXT_MAX_LENGTH)] = None
    revision: Annotated[int, Field(gt=0)]
    #: The style template a `style_script` binding is for; '' for every other stage.
    variant: str = Field(default_factory=str)


class SavePromptTemplateRequest(StrictModel):
    stage_id: PromptStageId
    language: Annotated[str, Field(pattern=PROMPT_LANGUAGE_PATTERN)]
    body: Annotated[str, Field(min_length=1, max_length=PROMPT_TEXT_MAX_LENGTH)]
    template_id: OpaqueId | None = None
    base_revision: Annotated[int, Field(gt=0)] | None = None

    _validate_body = field_validator("body")(_validate_plain_text)

    @model_validator(mode="after")
    def validate_revision_identity(self) -> SavePromptTemplateRequest:
        if (self.template_id is None) != (self.base_revision is None):
            raise ValueError("template_id and base_revision must be provided together")
        return self


class SaveProjectPromptBindingRequest(StrictModel):
    template_id: OpaqueId
    template_revision: Annotated[int, Field(gt=0)]
    project_override: Annotated[str | None, Field(max_length=PROMPT_TEXT_MAX_LENGTH)] = None
    base_revision: Annotated[int, Field(gt=0)] | None = None


class ResolvedPromptSection(StrictModel):
    kind: Literal["template", "project_override"]
    label: Annotated[str, Field(min_length=1, max_length=200)]
    text: Annotated[str, Field(max_length=PROMPT_TEXT_MAX_LENGTH)]


class ResolvedPromptDraft(StrictModel):
    stage_id: PromptStageId
    sections: list[ResolvedPromptSection]
    visible_text: Annotated[str, Field(min_length=1)]


PROMPT_STAGES = (
    PromptStageDefinition(
        stage_id="narrative_plan", label="Narrative plan", status="proposal_ready"
    ),
    PromptStageDefinition(stage_id="visual_plan", label="Visual plan", status="proposal_ready"),
    PromptStageDefinition(
        stage_id="caption_copy", label="Caption and copy", status="proposal_ready"
    ),
    # Story mode's Assist (spec 2026-10-27, 7): the prompt and the model its proposals use.
    PromptStageDefinition(stage_id="story_assist", label="Story Assist", status="proposal_ready"),
    # Auto-draft narration (spec 2026-10-31): the script prompt and the model that writes it.
    PromptStageDefinition(
        stage_id="narration_script", label="Narration script", status="proposal_ready"
    ),
)

#: Always sent to whatever writes words for a video, whatever a project's saved prompt says: a post
#: that calls someone a scammer is an accusation, not a verdict (wf_70ee8eb1).
ACCUSED_RULE = (
    "Someone accused of a crime or other wrongdoing is only accused: say so each time you mention "
    'them or the act (in Indonesian "terduga pelaku", "diduga menipu"), also in a headline or a '
    "card, even when the post, a photo or a comment calls them guilty or quotes a confession. "
    "Only a court's conviction stated in the facts makes it certain. Marking the person does not "
    'mark the act: "terduga pelaku mencuri tiket" still says they stole, so write "terduga pelaku '
    'diduga mencuri tiket". A mark on the act covers the person in that sentence: "guru agama '
    'diduga melecehkan siswi" needs no second one. What police or a court did (arrested, '
    "charged) needs no mark. Who someone is (a job, a school) is only claimed as well until the "
    "facts confirm it: "
    '"terduga pelaku, yang diduga mahasiswa", never "terduga mahasiswa". '
    "Never write the name of a "
    'private person who is only accused: write "terduga pelaku" with the initials of the name '
    'when the facts give it ("terduga pelaku B.C."), else "terduga pelaku" alone. A public '
    "figure or an official may be named."
)
#: Opens the description of a clip kept as background for a named suspect's story (operator,
#: 2026-12-27), so the planner, the Materials panel and the script all read what it is.
BACKGROUND_NOTE = "Background: victims' reports in general, not one suspect."
#: Opens the description of a clip from another moment of a wide story (spec 2026-12-29, 7),
#: followed by "(<Month YYYY>):" when its month is known, else ":", then what Vision saw.
OTHER_MOMENT_NOTE = "Another moment, not the event"
#: Opens the description of a clip of a separate, alike event (spec 2026-12-29 footage roles),
#: followed by "(<its place or date, as its caption gives it>):", then what Vision saw. The clip
#: is context: it plays only in the footage part, and the script says that it is another event.
CONTEXT_NOTE = "Another incident, not this story"
#: Ends the brackets when that event surely came first: only then may an opening say "again".
EARLIER_MARK = "; earlier"
#: The same for one line that Story Assist rewrites, short enough to leave room for the prompt.
ACCUSED_LINE_RULE = (
    'Someone accused of wrongdoing is only accused: keep or add "terduga" or "diduga", and give a '
    "private person's initials, never the name. A public figure may be named."
)
PROMPT_STARTERS: dict[PromptStageId, PromptStarterDefinition] = {
    "narration_script": PromptStarterDefinition(
        starter_id="starter_narration_script_v1",
        label="Narration script starter",
        language="id-ID",
        body=(
            "Kamu menulis narasi voiceover untuk video vertikal dari sebuah post media sosial.\n"
            "Seluruh narasi mengikuti alur Hook (masalah atau kejutan di 3 detik pertama), "
            "Tension (apa yang terjadi dan kenapa menarik), Solution (bukti dan reaksi), "
            "Call-To-Value (alasan penonton peduli atau ikut). Isi tiap beat mengikuti apa yang "
            "tampil di layar saat beat itu, seperti dijelaskan di pesan.\n"
            "Pakai hanya fakta yang diberikan: judul, deskripsi, figur, komentar dan transkrip. "
            "Jangan pernah mengarang nama, angka atau kutipan.\n"
            "Sebut figur dengan namanya. Kalimat pendek, mudah diucapkan, bahasa sehari-hari.\n"
            # The writer appends the answer's JSON shape to every prompt, saved or starter.
            "Pilih efek suara hanya dari daftar yang diberikan, dan hanya bila benar-benar pas."
        ),
    ),
    "story_assist": PromptStarterDefinition(
        starter_id="starter_story_assist_v1",
        label="Story Assist starter",
        language="en-US",
        body=(
            "You help someone finish a short vertical video made from a social media post.\n"
            "Rewrite the given text for the named story beat so it is shorter and clearer.\n"
            "Keep every fact and every name as given; never invent a name, number or quote.\n"
            # Story Assist appends the answer's JSON shape to every prompt, saved or starter.
            "Write in the language of the given text."
        ),
    ),
    "narrative_plan": PromptStarterDefinition(
        starter_id="starter_narrative_plan_v1",
        label="Narrative plan starter",
        language="id-ID",
        body=(
            "Buat rencana narasi untuk video vertikal.\n"
            "1. Hook 3 detik pertama: sebutkan masalah penonton.\n"
            "2. Konteks singkat: satu fakta pendukung.\n"
            "3. Alur cerita: tiga beat menuju kesimpulan.\n"
            "4. Ajakan akhir: satu ajakan yang jelas."
        ),
    ),
    "visual_plan": PromptStarterDefinition(
        starter_id="starter_visual_plan_v1",
        label="Visual plan starter",
        language="id-ID",
        body=(
            "Rencanakan visual pendukung untuk setiap beat narasi.\n"
            "1. Hook: rekaman close-up yang relevan.\n"
            "2. Konteks: b-roll lokasi atau aktivitas.\n"
            "3. Beat cerita: satu visual per beat, durasi singkat.\n"
            "4. Penutup: visual yang menguatkan ajakan."
        ),
    ),
    "caption_copy": PromptStarterDefinition(
        starter_id="starter_caption_copy_v1",
        label="Caption and copy starter",
        language="id-ID",
        body=(
            "Tulis teks publikasi yang ringkas.\n"
            "1. Hook satu kalimat yang membuat berhenti scroll.\n"
            "2. Dua kalimat konteks tanpa jargon.\n"
            "3. Tagar relevan maksimal tiga.\n"
            "4. Ajakan interaksi satu kalimat."
        ),
    ),
}


def resolve_prompt_draft(
    template: PromptTemplateRevision, binding: ProjectPromptBinding
) -> ResolvedPromptDraft:
    """Compose the exact visible resolved draft with labelled sections only."""
    if template.project_id != binding.project_id or template.stage_id != binding.stage_id:
        raise ValueError("prompt template and binding must share project and stage")
    sections = [ResolvedPromptSection(kind="template", label="Template", text=template.body)]
    if binding.project_override:
        sections.append(
            ResolvedPromptSection(
                kind="project_override", label="Project override", text=binding.project_override
            )
        )
    visible_text = "\n\n".join(f"{section.label}\n{section.text}" for section in sections)
    return ResolvedPromptDraft(
        stage_id=binding.stage_id, sections=sections, visible_text=visible_text
    )
