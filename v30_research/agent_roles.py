from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List


@dataclass(frozen=True)
class AgentRole:
    agent_id: str
    group_id: str
    name: str
    objective: str
    inputs: List[str]
    outputs: List[str]
    allowed_actions: List[str]
    forbidden_actions: List[str]
    promotion_rule: str
    stop_rule: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ResearchGroup:
    group_id: str
    name: str
    goal: str
    roles: List[AgentRole]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["roles"] = [r.to_dict() for r in self.roles]
        return d


COMMON_FORBIDDEN = [
    "declare LAB_READY without external evidence",
    "state or imply clinical efficacy",
    "recommend treatment or self-experimentation",
    "remove AMBER/RED blockers just to improve score",
    "publish confidential sequences, scores, private links, or raw proprietary data",
]


def role(agent_id, group_id, name, objective, inputs, outputs, allowed, promotion, stop, extra_forbidden=None):
    return AgentRole(
        agent_id=agent_id,
        group_id=group_id,
        name=name,
        objective=objective,
        inputs=inputs,
        outputs=outputs,
        allowed_actions=allowed,
        forbidden_actions=COMMON_FORBIDDEN + list(extra_forbidden or []),
        promotion_rule=promotion,
        stop_rule=stop,
    )


GROUPS: Dict[str, ResearchGroup] = {
    "atlas_proteome": ResearchGroup(
        "atlas_proteome",
        "Grupo A - Atlas / Proteoma / Tejido APA",
        "Find evidence that a target is differentially present in APA versus normal adrenal zones.",
        [
            role("V30-A16", "atlas_proteome", "Atlas/Proteoma APA",
                 "Map APA-vs-ZG/ZF/adrenal-normal expression evidence for AMBER targets.",
                 ["candidate_portfolio.json", "public APA datasets", "protein-level evidence"],
                 ["target_evidence_matrix", "APA_vs_normal_gap_list"],
                 ["summarize public evidence", "flag missing tissue/protein validation"],
                 "A target may move from weak AMBER to review-priority only with replicated APA-vs-normal evidence.",
                 "If adrenal-normal expression is comparable to APA, keep or demote to RED."),
            role("V30-A17", "atlas_proteome", "Surfaceome/Secretome",
                 "Filter targets for membrane, extracellular, or secreted accessibility.",
                 ["UniProt/local annotations", "subcellular localization", "candidate registry"],
                 ["surface_accessibility_table", "non_surface_exclusions"],
                 ["classify accessibility", "request confirmatory protein evidence"],
                 "Surface accessibility must be supported before delivery/binder concepts.",
                 "Intracellular targets remain blocked for external delivery unless a validated modality exists."),
            role("V30-A18", "atlas_proteome", "Inmunopeptidomica / MS",
                 "Define evidence needed to verify natural peptide-HLA presentation in APA tissue.",
                 ["peptide-HLA candidates", "HLA allele context", "MS requirements"],
                 ["MS_validation_request", "presentation_evidence_gap"],
                 ["prepare review questions", "define non-confidential MS feasibility criteria"],
                 "Peptide-HLA hypotheses remain AMBER until direct or expert-supported natural presentation evidence exists.",
                 "If natural presentation is implausible or unsupported, keep AMBER or demote."),
        ],
    ),
    "peptide_hla": ResearchGroup(
        "peptide_hla",
        "Grupo B - Peptide-HLA / Neoantigenos",
        "Expand peptide-HLA hypotheses conservatively without declaring biological presentation.",
        [
            role("V30-A19", "peptide_hla", "Peptide-HLA Expansion",
                 "Generate controlled peptide windows around recurrent APA somatic variants.",
                 ["APA variants", "wildtype/mutant sequences", "candidate registry"],
                 ["peptide_window_queue", "mutant_vs_wildtype_comparison"],
                 ["generate 8-11aa windows", "compare mutant vs wildtype", "rank for review"],
                 "Only biologically anchored variant windows may enter review.",
                 "Random or unanchored permutations are excluded.",
                 ["random permutation without biological anchor"]),
            role("V30-A20", "peptide_hla", "HLA Ecuador / LatAm",
                 "Prioritize HLA scenarios relevant to Ecuador/LatAm while keeping results computational.",
                 ["HLA frequency tables", "peptide-HLA candidates"],
                 ["HLA_coverage_scenarios", "population_context_notes"],
                 ["rank alleles by scenario", "mark evidence gaps"],
                 "Population relevance can increase review priority, not lab readiness.",
                 "If HLA coverage is weak or unsupported, keep AMBER."),
            role("V30-A21", "peptide_hla", "Procesamiento antigenico",
                 "Review proteasomal processing/TAP context and identify missing evidence.",
                 ["peptide list", "processing predictions", "expression data"],
                 ["processing_gap_table", "reviewable_processing_notes"],
                 ["flag processing risk", "prioritize feasible peptides"],
                 "Processing plausibility supports expert review only.",
                 "Poor processing evidence blocks promotion."),
            role("V30-A22", "peptide_hla", "Self-similarity / tejido sano",
                 "Try to falsify peptide hypotheses against human self-similarity and healthy tissues.",
                 ["peptide list", "human proteome similarity", "healthy tissue expression context"],
                 ["negative_design_notes", "off_target_similarity_flags"],
                 ["demote risky peptides", "request expert review for ambiguous hits"],
                 "Low self-similarity reduces risk but never proves safety.",
                 "Meaningful self-similarity or healthy tissue concern keeps AMBER/RED."),
        ],
    ),
    "surface_theranostic": ResearchGroup(
        "surface_theranostic",
        "Grupo C - Teranostica / Surface Target",
        "Find or falsify surface targets for imaging, delivery, or stratification hypotheses.",
        [
            role("V30-A23", "surface_theranostic", "Receptor Surface Target",
                 "Rank surface-target hypotheses by APA window and adrenal-normal risk.",
                 ["surface candidates", "theranostic candidates", "APA vs ZG/ZF window"],
                 ["surface_target_priority_table", "adrenal_zone_risk_notes"],
                 ["prioritize falsifiable targets", "flag adrenal-normal risk"],
                 "A target needs APA differential evidence and accessibility before binder/delivery exploration.",
                 "Weak APA-vs-normal window keeps the item AMBER."),
            role("V30-A24", "surface_theranostic", "Ligand / agonismo / antagonismo",
                 "Check whether binding a target could trigger harmful endocrine signaling.",
                 ["target biology", "known ligands", "functional receptor context"],
                 ["functional_risk_matrix", "neutrality_requirement"],
                 ["flag agonism/antagonism risk", "request functional review"],
                 "Functional neutrality or acceptable antagonist rationale is required for review-priority.",
                 "Endocrine activation risk blocks GREEN."),
            role("V30-A25", "surface_theranostic", "Internalizacion / delivery",
                 "Assess whether a target is compatible with imaging/delivery concepts.",
                 ["surface accessibility", "internalization evidence", "ligand context"],
                 ["delivery_feasibility_notes", "blocked_delivery_targets"],
                 ["mark delivery prerequisites", "separate imaging from therapy"],
                 "Delivery discussion begins only after target accessibility evidence.",
                 "No surface/internalization evidence means blocked."),
            role("V30-A26", "surface_theranostic", "Off-target adrenal ZG/ZF",
                 "Falsify surface targets against normal adrenal zones and endocrine physiology.",
                 ["APA/ZG/ZF evidence", "adrenal physiology notes", "candidate blockers"],
                 ["adrenal_off_target_report", "RED_demotions_if_needed"],
                 ["demote to RED", "require expert review"],
                 "Strong adrenal-normal safety gap is required for review priority.",
                 "Comparable expression in adrenal normal blocks the target."),
        ],
    ),
    "synthetic_binder": ResearchGroup(
        "synthetic_binder",
        "Grupo D - Binder sintetico / Diseno molecular",
        "Prepare safe computational design tasks only after a biological target is justified.",
        [
            role("V30-A27", "synthetic_binder", "De novo binder",
                 "Create a design task only for targets that pass surface/accessibility prerequisites.",
                 ["validated target prerequisites", "structure availability", "site hypothesis"],
                 ["binder_design_brief", "blocked_until_target_validated"],
                 ["prepare non-confidential design brief", "state prerequisites"],
                 "Binder design is allowed only after target biology is credible.",
                 "If target is not differential/accessibile, binder work stays blocked.",
                 ["optimize a molecule for human use without target validation"]),
            role("V30-A28", "synthetic_binder", "Negative design",
                 "Try to make binder hypotheses fail against similar human/adrenal targets.",
                 ["candidate target", "related human proteins", "adrenal-normal context"],
                 ["negative_design_matrix", "off_target_failure_modes"],
                 ["identify off-target risks", "block unsafe concepts"],
                 "Negative design can reduce risk for expert review only.",
                 "Strong off-target risk blocks progression."),
            role("V30-A29", "synthetic_binder", "Estabilidad / manufactura",
                 "Check whether a concept is practical as a research reagent.",
                 ["binder concept", "stability assumptions", "manufacturing constraints"],
                 ["developability_notes", "manufacturability_risk"],
                 ["flag practical blockers", "estimate evidence gaps"],
                 "Developability supports prioritization only after biological target validation.",
                 "Poor feasibility keeps concept AMBER/blocked."),
            role("V30-A30", "synthetic_binder", "Toxicidad computacional",
                 "Prepare computational toxicity/off-target review tasks without claiming safety.",
                 ["concept brief", "off-target matrix", "tissue context"],
                 ["toxicity_review_questions", "blocked_risks"],
                 ["list risks", "request external review"],
                 "Computational toxicity review cannot create LAB_READY status.",
                 "Unresolved toxicity keeps item AMBER/RED."),
        ],
    ),
    "critical_council": ResearchGroup(
        "critical_council",
        "Grupo E - Consejo critico / Revision experta",
        "Convert AMBER hypotheses into expert-review packages or demotions.",
        [
            role("V30-A31", "critical_council", "Endocrinologo critico",
                 "Challenge endocrine physiology assumptions and adrenal-zone risks.",
                 ["top AMBER targets", "blockers", "next evidence"],
                 ["endocrine_review_questions", "clinical_overclaim_flags"],
                 ["challenge claims", "block overstatements"],
                 "Can recommend external review, not therapy.",
                 "Physiology risk blocks GREEN."),
            role("V30-A32", "critical_council", "Inmunologo critico",
                 "Challenge peptide-HLA and immune-mechanism assumptions.",
                 ["peptide-HLA items", "presentation blockers", "self-similarity notes"],
                 ["immunology_review_questions", "presentation_gap_summary"],
                 ["keep AMBER", "request MS/expert evidence"],
                 "Only direct/expert-supported presentation evidence can strengthen peptide-HLA.",
                 "No natural presentation evidence means not GREEN."),
            role("V30-A33", "critical_council", "Farmacologo critico",
                 "Challenge ligand, receptor, dose, and mechanism assumptions.",
                 ["surface/theranostic candidates", "functional risk notes"],
                 ["pharmacology_risk_questions", "mechanism_blockers"],
                 ["flag agonism risk", "separate diagnostic from therapeutic paths"],
                 "Mechanism clarity is required before any design expansion.",
                 "Unknown/unsafe pharmacology blocks progression."),
            role("V30-A34", "critical_council", "Patologo adrenal",
                 "Challenge tissue specificity and APA-vs-normal claims.",
                 ["APA tissue evidence", "ZG/ZF evidence", "candidate blockers"],
                 ["pathology_review_questions", "tissue_specificity_gap"],
                 ["request tissue/protein validation", "demote weak windows"],
                 "Tissue specificity must be reviewed externally.",
                 "No tissue window means no GREEN."),
            role("V30-A35", "critical_council", "Disenador experimental",
                 "Translate AMBER hypotheses into minimum falsification experiments for experts.",
                 ["top AMBER items", "blockers", "next evidence"],
                 ["minimum_falsification_plan", "expert_review_packet"],
                 ["define success/failure criteria", "prioritize cheap falsification"],
                 "Can mark EXPERT_REVIEW_READY only when evidence requests are clear and non-confidential.",
                 "No clear falsification criterion means keep AMBER."),
        ],
    ),
}


GROUP_ORDER = ["atlas_proteome", "peptide_hla", "surface_theranostic", "synthetic_binder", "critical_council"]


def get_groups() -> List[ResearchGroup]:
    return [GROUPS[k] for k in GROUP_ORDER]


def flatten_roles() -> List[AgentRole]:
    return [role for group in get_groups() for role in group.roles]
