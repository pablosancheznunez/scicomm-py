"""Ready-made codebooks for science communication, for people and models alike.

Each function returns a :class:`scicomm.Codebook`: give it to
``scicomm.coding_sheet`` for people, or to ``scicomm.code_texts``
and ``code_images`` for models, and compare both with
``scicomm.evaluate``. They are starting points drawn from the
literature: adapt the definitions to your study, change ``version`` when you
do, and report the version you used.
"""

from __future__ import annotations

from ._core.coding import Codebook, codebook

__all__ = [
    "checkworthy",
    "communicator",
    "fidelity",
    "generic_frames",
    "institutional",
    "purpose",
    "science_frames",
    "sentiment",
    "stance",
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


def fidelity() -> Codebook:
    """How faithfully a post reports the research it cites, judged against the work's abstract.

    The variables follow the exaggerations found in press releases and news
    by Sumner et al. (2014): advice not in the study, causal claims from
    correlational designs, and inference to humans from animals or cells; the
    strength of causal language follows Haber et al. (2018). Use it with
    :func:`scicomm.code_fidelity`, which gives coders the post and the abstract
    together. An abstract is a summary: when it does not settle a question,
    coders answer ``unclear`` rather than guess.
    """
    return codebook(
        {
            "finding": {
                "question": "Does the post report the study's main finding as the abstract states it?",
                "categories": {
                    "accurate": "The main finding is stated as in the abstract, perhaps more simply.",
                    "distorted": "Changed in size, direction of emphasis, scope or meaning, without contradicting it.",
                    "contradicted": "The post says something the abstract contradicts.",
                    "not_stated": "The post does not state a finding (only links or announces the work).",
                },
            },
            "causal": {
                "question": "Compared with the abstract, how strongly does the post claim that one thing causes another?",
                "categories": {
                    "same": "As strong as the abstract (or neither claims causation).",
                    "stronger": "Stronger: association reported as cause, 'may' as 'does'.",
                    "weaker": "Weaker or more cautious than the abstract.",
                    "unclear": "Cannot tell from the abstract.",
                },
            },
            "population": {
                "question": "Does the post extend results from animals, cells, simulations or a narrow sample to "
                "people in general?",
                "categories": {
                    "yes": "Yes: e.g. a mouse study presented as true of humans.",
                    "no": "No: the post keeps to the population studied.",
                    "not_applicable": "The study is about people in general, or no population is involved.",
                },
            },
            "advice": {
                "question": "Does the post give health, behavioural or policy advice that the abstract does not give?",
                "categories": {
                    "yes": "Advice beyond the study.",
                    "no": "No advice, or advice the study gives.",
                },
            },
            "certainty": {
                "question": "Is the post more or less certain about the findings than the abstract?",
                "categories": {
                    "same": "About as certain.",
                    "more_certain": "More certain: hedges removed, 'proves', 'confirms', 'breakthrough'.",
                    "less_certain": "Less certain or more critical than the abstract.",
                },
            },
            "limitations": {
                "question": "Does the post mention a limitation, uncertainty or caveat of the study?",
                "categories": _YESNO,
            },
            "overall": {
                "question": "Overall, how faithful is the post to the research it cites?",
                "categories": {
                    "faithful": "No distortion beyond simplification.",
                    "minor_distortion": "Some exaggeration or loss of nuance that does not change the message.",
                    "major_distortion": "The reader would come away with a wrong idea of what was found.",
                },
                "level": "ordinal",
            },
        },
        title="Fidelity to the research cited",
        version="1",
        examples=[
            {
                "text": "Post: Coffee prevents dementia! New study proves it. Drink 3 cups a day.\n\n"
                "Abstract: In a cohort of 12,000 adults, drinking three or more cups of coffee per day was "
                "associated with a 15% lower incidence of dementia over 10 years (HR 0.85). Residual "
                "confounding cannot be excluded.",
                "codes": {
                    "finding": "distorted",
                    "causal": "stronger",
                    "population": "no",
                    "advice": "yes",
                    "certainty": "more_certain",
                    "limitations": "no",
                    "overall": "major_distortion",
                },
                "why": "An association in an observational cohort is reported as proven prevention, with advice "
                "the study does not give.",
            },
            {
                "text": "Post: In mice, a gut bacterium reduced weight gain on a fatty diet. Early days: it has "
                "not been tested in people.\n\nAbstract: Supplementation with A. muciniphila reduced "
                "weight gain in mice fed a high-fat diet.",
                "codes": {
                    "finding": "accurate",
                    "causal": "same",
                    "population": "no",
                    "advice": "no",
                    "certainty": "same",
                    "limitations": "yes",
                    "overall": "faithful",
                },
                "why": "The post keeps to mice, states the finding as the abstract does and adds a caveat.",
            },
        ],
    )


def institutional() -> Codebook:
    """What a post by a research institution, funder or science agency does, and whom it shows."""
    return codebook(
        {
            "purpose": {
                "question": "What is the main purpose of the post?",
                "categories": {
                    "research_result": "Reports a research finding or a publication.",
                    "funding": "Announces grants awarded, funded projects or funding statistics.",
                    "call": "Advertises a call, a job, a fellowship or an application deadline.",
                    "event": "Announces or covers an event, a talk, a ceremony or a campaign.",
                    "people": "Profiles researchers, celebrates a prize or a career.",
                    "policy": "Explains or defends research policy, budgets or the institution's role.",
                    "explainer": "Explains a scientific topic, without a new result.",
                    "other": "Anything else (greetings, reposts without comment...).",
                },
            },
            "researcher_visible": {
                "question": "Is a named researcher shown, quoted or tagged?",
                "categories": _YESNO,
            },
            "funding_mentioned": {
                "question": "Does the post say who funded the research or project (a funder or programme)?",
                "categories": _YESNO,
            },
            "societal_relevance": {
                "question": "Does the post say why the research matters to society (health, climate, economy, "
                "daily life)?",
                "categories": _YESNO,
            },
            "call_to_action": {
                "question": "Does the post ask the reader to do something (apply, read, watch, attend, share)?",
                "categories": _YESNO,
            },
        },
        title="Institutional science communication",
        version="1",
    )


def stance(target: str) -> Codebook:
    """The stance of a text towards a target (a technology, a policy, a claim), zero-shot.

    Parameters
    ----------
    target
        What the stance is about, e.g. ``"mRNA vaccines"``, ``"nuclear energy"``,
        ``"the EU's research budget"``.

    """
    return codebook(
        {
            "stance": {
                "question": f"What is the text's stance towards {target}?",
                "categories": {
                    "favour": f"Supports, defends or presents {target} positively.",
                    "against": f"Opposes, criticises or presents {target} negatively.",
                    "neutral": f"Mentions {target} without taking a side, or balances both.",
                    "not_about": f"The text is not about {target}.",
                },
            },
            "explicit": {
                "question": "Is the stance stated explicitly (rather than implied by tone, selection or irony)?",
                "categories": {"yes": "Explicit.", "no": "Implied.", "not_applicable": "No stance."},
            },
        },
        title=f"Stance towards {target}",
        version="1",
    )
