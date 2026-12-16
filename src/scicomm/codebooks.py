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
    "claims",
    "communicator",
    "fidelity",
    "generic_frames",
    "health_news",
    "institutional",
    "news_images",
    "purpose",
    "reproducibility",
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


def reproducibility() -> Codebook:
    """What a news item, press release or post tells readers about reproducibility and open science.

    Covers replication (reported, failed, needed, debated), the review status
    (preprint or peer reviewed), open science practices (preregistration, open
    data, open code, open access), and the information a reader needs to judge
    how far to trust a result: design, sample, limitations, statistical
    uncertainty, independent voices, funding and conflicts, novelty claims, and
    the source. The items draw on criteria for health news quality (Schwitzer,
    2008; HealthNewsReview.org) and on studies of exaggeration in press
    releases and news (Sumner et al., 2014). Code what the piece says, not
    what the study did: :func:`scicomm.reproducibility_gap` compares both.
    """
    present = {"yes": "The piece says it.", "no": "The piece does not say it."}
    return codebook(
        {
            "replication": {
                "question": "What does the piece say about whether the result has been, or needs to be, replicated "
                "or reproduced by others?",
                "categories": {
                    "not_mentioned": "Nothing about replication, confirmation by others or reproducibility.",
                    "replicated": "Says the result confirms or replicates earlier work, or has been confirmed by "
                    "other teams.",
                    "not_replicated": "Says the result, or earlier ones it builds on, failed to replicate or are "
                    "contested by other studies.",
                    "needs_replication": "Says the result must be confirmed or replicated (by others, in larger "
                    "samples, in people).",
                    "debate": "Discusses reproducibility in general: the replication crisis, open science, "
                    "publication bias.",
                },
            },
            "review_status": {
                "question": "Does the piece say whether the study has been peer reviewed?",
                "categories": {
                    "peer_reviewed": "Says it was peer reviewed or published in a journal.",
                    "preprint": "Says it is a preprint, or not yet peer reviewed.",
                    "not_stated": "Says neither.",
                },
            },
            "preregistration": {
                "question": "Does the piece say the study, or trial, was registered or preregistered in advance?",
                "categories": present,
            },
            "open_data": {
                "question": "Does the piece say the study's data are openly available to others?",
                "categories": present,
            },
            "open_code": {
                "question": "Does the piece say the study's code, software or models are openly available?",
                "categories": present,
            },
            "open_access": {
                "question": "Does the piece say the article is free to read (open access), or link a free version?",
                "categories": present,
            },
            "design": {
                "question": "Does the piece say what kind of study it is (trial, observational, in mice, in "
                "cells, simulation, survey, review)?",
                "categories": present,
            },
            "sample": {
                "question": "Does the piece say how many people, animals or cases were studied?",
                "categories": present,
            },
            "limitations": {
                "question": "Does the piece mention a limitation, uncertainty or caveat of the study?",
                "categories": present,
            },
            "uncertainty": {
                "question": "Does the piece give statistical uncertainty or the size of the effect (intervals, "
                "margins, absolute risks, effect sizes), beyond 'significant'?",
                "categories": present,
            },
            "independent_voice": {
                "question": "Does the piece quote or cite an expert who was not involved in the study?",
                "categories": present,
            },
            "funding_conflicts": {
                "question": "Does the piece say who funded the study, or whether the authors have conflicts of "
                "interest?",
                "categories": present,
            },
            "novelty_claim": {
                "question": "Does the piece present the result as a first, a breakthrough or definitive, without "
                "noting that it needs confirmation?",
                "categories": present,
            },
            "source": {
                "question": "Could a reader find the study from the piece (link, DOI, or journal and title or "
                "authors)?",
                "categories": present,
            },
            "overall": {
                "question": "Overall, how well could a reader judge from the piece how far the result can be "
                "trusted and reproduced?",
                "categories": {
                    "low": "Little or nothing on design, uncertainty, review status, replication or openness.",
                    "medium": "Some of it.",
                    "high": "Enough to judge the strength and reproducibility of the evidence.",
                },
                "level": "ordinal",
            },
        },
        title="Reproducibility and open science in science communication",
        version="1",
        examples=[
            {
                "text": "Un nuevo estudio demuestra que el chocolate negro mejora la memoria. Los investigadores, "
                "por primera vez, han descubierto el mecanismo. El trabajo se publica en la revista Nutrients.",
                "codes": {
                    "replication": "not_mentioned",
                    "review_status": "peer_reviewed",
                    "preregistration": "no",
                    "open_data": "no",
                    "open_code": "no",
                    "open_access": "no",
                    "design": "no",
                    "sample": "no",
                    "limitations": "no",
                    "uncertainty": "no",
                    "independent_voice": "no",
                    "funding_conflicts": "no",
                    "novelty_claim": "yes",
                    "source": "yes",
                    "overall": "low",
                },
                "why": "Names the journal but says nothing about design, sample, uncertainty or the need for "
                "confirmation, and presents the result as a first.",
            },
            {
                "text": "The preregistered trial randomised 1,200 adults; the drug cut migraine days by 1.2 a month "
                "(95% CI 0.8 to 1.6). Data and code are on OSF. 'It needs replicating in other populations,' "
                "said Dr Lee, who was not involved. The preprint on medRxiv has not been peer reviewed. The "
                "study was funded by the manufacturer.",
                "codes": {
                    "replication": "needs_replication",
                    "review_status": "preprint",
                    "preregistration": "yes",
                    "open_data": "yes",
                    "open_code": "yes",
                    "open_access": "yes",
                    "design": "yes",
                    "sample": "yes",
                    "limitations": "yes",
                    "uncertainty": "yes",
                    "independent_voice": "yes",
                    "funding_conflicts": "yes",
                    "novelty_claim": "no",
                    "source": "yes",
                    "overall": "high",
                },
                "why": "Design, sample, interval, openness, review status, funding and an independent call for "
                "replication are all there; a medRxiv preprint is free to read.",
            },
        ],
    )


def claims() -> Codebook:
    """How strongly a piece claims, to validate :func:`scicomm.claim_strength` (Sumner et al., 2014; Adams et al., 2017)."""
    return codebook(
        {
            "claim_level": {
                "question": "What is the strongest claim the piece (headline or text) makes about the main finding?",
                "categories": {
                    "none": "No claim about a relation between two things.",
                    "correlational": "A relation without cause: 'is associated with', 'linked to', 'more likely'.",
                    "hedged": "A cause stated as possible: 'may reduce', 'could prevent', 'might cause'.",
                    "causal": "A cause stated as fact: 'reduces', 'prevents', 'causes', 'cures'.",
                },
            },
            "advice": {
                "question": "Does the piece advise readers what to do (eat, avoid, take, should), beyond reporting?",
                "categories": _YESNO,
            },
            "animal_to_human": {
                "question": "Is research in animals or cells presented as if it applied to people "
                "(the headline or a claim about people without saying it was in animals or cells)?",
                "categories": {**_YESNO, "not_applicable": "The research was not in animals or cells."},
            },
            "relative_only": {
                "question": "Are benefits or risks given only in relative terms (halves the risk, 30% less), "
                "without absolute figures (3 in 1,000)?",
                "categories": {**_YESNO, "not_applicable": "No benefits or risks are quantified."},
            },
        },
        title="Claims and exaggeration",
        version="1",
    )


def health_news() -> Codebook:
    """The ten criteria of health news quality of HealthNewsReview.org and Media Doctor."""
    yes_no_na = {**_YESNO, "not_applicable": "The criterion does not apply to this story."}

    def item(q: str) -> dict[str, object]:
        return {"question": q, "categories": yes_no_na}

    return codebook(
        {
            "costs": item("Does the story discuss the costs of the intervention?"),
            "benefits": item("Does the story quantify the benefits in a meaningful way (absolute terms)?"),
            "harms": item("Does the story explain the harms or side effects?"),
            "evidence": item("Does the story grasp the quality of the evidence (design, limitations)?"),
            "disease_mongering": {
                "question": "Does the story avoid disease mongering (exaggerating a condition, or "
                "medicalising normal states)?",
                "categories": yes_no_na,
            },
            "sources": item("Does the story use independent sources and identify conflicts of interest?"),
            "alternatives": item("Does the story compare the new approach with existing alternatives?"),
            "availability": item("Does the story establish the availability of the intervention?"),
            "novelty": item("Does the story establish the true novelty of the approach?"),
            "beyond_release": item("Does the story go beyond a press release (not relying on it alone)?"),
        },
        title="Health news quality (HealthNewsReview.org criteria)",
        version="1",
    )


def news_images() -> Codebook:
    """What the lead image of a science news story shows (for zero-shot coding with CLIP or for people)."""
    return codebook(
        {
            "image_kind": {
                "question": "What does the image mainly show?",
                "categories": {
                    "scientist": "a photo of a scientist or researcher at work, in a laboratory or field",
                    "portrait": "a portrait photo of a person posing, looking at the camera",
                    "laboratory": "a photo of laboratory equipment, test tubes, pipettes or a microscope",
                    "patient_public": "a photo of patients, a doctor with a patient, or ordinary people",
                    "nature": "a photo of animals, plants or a landscape",
                    "microscopy": "a microscope image of cells, bacteria, viruses or molecules",
                    "space": "an astronomical image of planets, stars, galaxies or space",
                    "data": "a chart, graph, map or infographic",
                    "symbolic_stock": "a stock illustration or symbolic image, such as a glowing brain, a DNA "
                    "helix or pills on a table",
                    "food_product": "a photo of food, drinks, medicines or a product",
                    "other": "another kind of image",
                },
            },
        },
        title="Images of science news",
        version="1",
    )
