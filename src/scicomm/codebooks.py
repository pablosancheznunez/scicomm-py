"""Ready-made codebooks for science communication, for people and models alike.

Each function returns a :class:`contentcoding.Codebook`: give it to
``contentcoding.coding_sheet`` for people, or to ``contentcoding.code_texts``
and ``code_images`` for models, and compare both with
``contentcoding.evaluate``. They are starting points drawn from the
literature: adapt the definitions to your study, change ``version`` when you
do, and report the version you used.
"""

from __future__ import annotations

from contentcoding import Codebook, codebook

__all__ = [
    "checkworthy",
    "communicator",
    "generic_frames",
    "purpose",
    "science_frames",
    "sentiment",
    "visual_science",
]

_YESNO = {"yes": "Present.", "no": "Absent."}


def generic_frames() -> Codebook:
    """The five generic news frames of Semetko and Valkenburg (2000), each present or absent."""
    return codebook(
        {
            "responsibility": {
                "question": "Does the text attribute responsibility for a problem, or for solving it, "
                "to a government, institution, group or person?",
                "categories": _YESNO,
            },
            "human_interest": {
                "question": "Does the text give the issue a human face, a personal story or an emotional angle?",
                "categories": _YESNO,
            },
            "conflict": {
                "question": "Does the text present disagreement or conflict between people, groups, "
                "institutions or countries?",
                "categories": _YESNO,
            },
            "morality": {
                "question": "Does the text put the issue in moral, ethical or religious terms, "
                "or say how people ought to behave?",
                "categories": _YESNO,
            },
            "economic": {
                "question": "Does the text mention financial gains or losses, costs, or economic "
                "consequences?",
                "categories": _YESNO,
            },
        },
        title="Generic frames (Semetko & Valkenburg, 2000)",
        version="1",
    )


def science_frames() -> Codebook:
    """The dominant frame among Nisbet's (2009) typology of frames in science communication."""
    return codebook(
        {
            "science_frame": {
                "question": "Which frame dominates how the text presents the science?",
                "categories": {
                    "social_progress": "Science as improving quality of life, health or solving problems.",
                    "economic_development": "Science as investment, competitiveness or economic benefit or harm.",
                    "morality_ethics": "Right or wrong, respecting or crossing ethical limits.",
                    "scientific_uncertainty": "What is known and unknown; consensus, doubt, need for more research.",
                    "pandoras_box": "Runaway science: a call for caution in the face of possible catastrophe.",
                    "public_accountability": "Science in the public interest, or controlled by special interests; "
                    "transparency, misconduct, ownership.",
                    "middle_way": "A compromise position between polarised views.",
                    "conflict_strategy": "A game among elites: who is winning or losing a debate.",
                    "none": "No science frame: the text does not deal with science.",
                },
                "instructions": "Choose the single frame that organises most of the text.",
            }
        },
        title="Science frames (Nisbet, 2009)",
        version="1",
    )


def checkworthy() -> Codebook:
    """Claims in a text: whether there is a factual claim about research and whether it should be checked."""
    return codebook(
        {
            "claim": {
                "question": "What is the main kind of statement in the text?",
                "categories": {
                    "factual_research": "A factual statement about scientific findings, evidence or data.",
                    "factual_other": "A factual statement not about research.",
                    "opinion": "An opinion, recommendation or value judgement.",
                    "no_claim": "No claim: a question, greeting, joke, announcement or the like.",
                },
            },
            "checkworthy": {
                "question": "Would a fact-checker consider the main claim worth checking (verifiable and "
                "of public interest, or potentially harmful if false)?",
                "categories": _YESNO,
            },
            "source_given": {
                "question": "Does the text name or link the source of its claim (a study, journal, "
                "institution or expert)?",
                "categories": _YESNO,
            },
            "overstatement": {
                "question": "Does the text state the findings with more certainty or generality than research "
                "usually allows (correlation as causation, animal or cell results as human, "
                "'proves', 'cures')?",
                "categories": {"yes": "Overstated.", "no": "Not overstated.", "unclear": "Cannot tell."},
            },
        },
        title="Check-worthy claims",
        version="1",
    )


def communicator() -> Codebook:
    """Who is communicating, judged from the account name, description and the post."""
    return codebook(
        {
            "communicator": {
                "question": "Who is communicating?",
                "categories": {
                    "scientist": "A researcher or academic speaking as such.",
                    "health_professional": "A physician, nurse, pharmacist or other health professional.",
                    "institution": "A university, research centre, hospital, scientific society or funder.",
                    "journalist_media": "A journalist or a media outlet.",
                    "creator": "A content creator or influencer who is not a scientist.",
                    "government": "A government, public agency or politician.",
                    "company": "A company or brand.",
                    "advocacy": "An NGO, patient association or activist.",
                    "citizen": "A member of the public speaking for themselves.",
                    "unclear": "Cannot tell.",
                },
            }
        },
        title="Communicator",
        version="1",
    )


def purpose() -> Codebook:
    """The main communicative purpose of a post."""
    return codebook(
        {
            "purpose": {
                "question": "What is the main purpose of the post?",
                "categories": {
                    "inform": "Report news or findings.",
                    "explain": "Explain how something works or what findings mean.",
                    "persuade": "Convince the audience to believe or do something.",
                    "entertain": "Amuse or surprise, with science as the material.",
                    "promote": "Promote a person, institution, product or event.",
                    "debate": "Take part in a controversy or answer others.",
                    "other": "None of these.",
                },
            }
        },
        title="Communicative purpose",
        version="1",
    )


def sentiment() -> Codebook:
    """Overall sentiment towards the science discussed, and the main emotion expressed."""
    return codebook(
        {
            "sentiment": {
                "question": "What is the overall tone towards the science or scientists discussed?",
                "categories": ["negative", "neutral", "positive"],
                "level": "ordinal",
            },
            "emotion": {
                "question": "Which emotion does the text mainly express or appeal to?",
                "categories": ["none", "fear", "anger", "hope", "joy", "surprise", "sadness", "disgust"],
            },
        },
        title="Sentiment and emotion",
        version="1",
    )


def visual_science() -> Codebook:
    """What an image or video frame shows, for the visual communication of science."""
    return codebook(
        {
            "content": {
                "question": "What does the image mainly show?",
                "categories": {
                    "person": "One or more people, as the main subject.",
                    "laboratory": "Laboratory, equipment, instruments or a research setting.",
                    "nature": "Organisms, landscapes, space or natural phenomena.",
                    "data_visualisation": "A chart, map of data or infographic with data.",
                    "diagram": "A diagram, scheme or explanatory illustration without data.",
                    "text": "Mostly text: a slide, quote card, headline or screenshot of a document.",
                    "product": "A product, drug, device or food.",
                    "other": "Anything else.",
                },
            },
            "scientist_shown": {
                "question": "Is a scientist or health professional shown (lab coat, lab, lecture, "
                "identified as such)?",
                "categories": _YESNO,
            },
            "text_overlay": {
                "question": "Is there written text on the image (titles, captions, labels)?",
                "categories": _YESNO,
            },
            "stereotype": {
                "question": "Does the image use a stereotyped visual of science (glowing flasks, DNA helix, "
                "brain made of circuits, person in white coat looking at a test tube)?",
                "categories": _YESNO,
            },
        },
        title="Visual science communication",
        version="1",
    )
