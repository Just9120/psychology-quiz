# GLOSSARY-GLOBAL-QUALITY-ALIGNMENT-001 — global glossary quality alignment

> Контекст документа: прежний review/RFC с ограниченным scope и Evidence на описанную в нём версию. Согласованные требования — [spec](../project-spec.md), текущие AC/findings и выбор работы — [рабочее состояние](../../README.md#рабочее-состояние). Старые рекомендации и слова «current/ready» не подтверждают новые AC и не разрешают реализацию.

## 1. Executive summary

- Total active topics reviewed: **8**.
- Total glossary entries before: **96**.
- Total glossary entries after: **96**.
- Entries changed: **53**.
- `source_ref` corrections: **0**; all existing `question:*` references were retained and validated against approved repository questions, while `supplied_snippet:*` provenance remains explicitly limited.
- Terminology/clarity corrections: **5 entries** (`qual_methods_qualitative_methods`, `qual_methods_case_study`, `qual_methods_phenomenological_openness`, `qual_methods_researcher_bias`, `type_of_higher_nervous_activity`).
- Deterministic metadata corrections: **48 entries** had `confusable_with` metadata added or expanded to document same-topic close distractor risks already supported by repository questions or supplied snippets.
- Unresolved review-needed items: **source/SME validation remains needed** for original-source fidelity, especially supplied-snippet qualitative-methods entries and broad cross-course concepts such as validity, hypothesis, attention, and consultant-client stance terms.
- Readiness confirmation: all **8** active topics remain ready for **5 questions / 10 questions / all available entries**; no topic fell below 10 approved entries.

This pass is a repository-evidence alignment baseline. It does not certify glossary entries against external source packs.

## 2. Per-topic audit table

| Topic ID | Entries before | Entries after | Findings reviewed | Corrections made | Remaining review-needed items |
|---|---:|---:|---|---:|---|
| `vvedenie_v_professiyu` | 12 | 12 | Role boundaries, confidentiality/consent, autonomy/client-centeredness, empathy/listening close distractors. | 9 | Source-pack/SME confirmation of professional-boundary wording if later source materials differ. |
| `obschaya_psihologiya` | 12 | 12 | Hypothesis/experiment, sensation/perception, attention/stability close distractors; question refs. | 6 | Original-source confirmation for broad general-psychology formulations. |
| `fiziologiya_cheloveka` | 12 | 12 | Neuron-part distinctions, CNS/PNS distinction, reflex vs reflex principle; question refs. | 6 | None blocking; future source review can refine physiology wording. |
| `fiziologiya_vnd` | 12 | 12 | Conditioned/unconditioned reflex distinction, excitation/inhibition/balance cluster, VND alias usability. | 6 | Source review may further normalize VND abbreviation usage. |
| `psihofiziologiya` | 12 | 12 | Neuron/synapse cluster and attention-resource/filtering/inhibition cluster; question refs. | 7 | Cross-topic neuron duplication is intentional but should remain monitored. |
| `osnovy_eksperimentalnoy_psihologii` | 10 | 10 | Validity, confound/alternative explanation, hypothesis/operationalization, hindsight aliases; question refs. | 4 | Original-source confirmation for validity and hindsight terminology. |
| `kachestvennye_metody_issledovaniya` | 14 | 14 | Supplied-snippet provenance, topic-label risk, Russian/English display, openness/subject/not-knowing and method/reflection/contact clusters. | 8 | Highest provenance limitation: supplied snippets remain not equivalent to original-source certification. |
| `psychological_consulting` | 12 | 12 | Complaint/request, listening/feelings/questions, rapport/contract distinctions; question refs. | 7 | SME review may later refine consulting-process terminology. |

## 3. Change ledger

| Topic | Entry ID | Field changed | Before summary | After summary | Repository evidence / question IDs | Reason |
|---|---|---|---|---|---|---|
| `vvedenie_v_professiyu` | `psychologist_consultant_role` | `confusable_with` | No close distractor metadata. | Linked to psychiatrist distinction. | `question:m1_intro_001`, `question:m1_intro_002` | Same-topic professional-role contrast. |
| `vvedenie_v_professiyu` | `psychiatrist_difference` | `confusable_with` | No close distractor metadata. | Linked to psychologist-consultant role. | `question:m1_intro_002`, `question:m1_intro_001` | Same-topic role-boundary contrast. |
| `vvedenie_v_professiyu` | `confidentiality` | `confusable_with` | No close distractor metadata. | Linked to professional boundary and informed consent. | `question:m1_intro_004`, `question:m1_intro_005`, `question:m1_intro_006` | Ethics/frame terms can be close answer distractors. |
| `vvedenie_v_professiyu` | `professional_boundary` | `confusable_with` | No close distractor metadata. | Linked to confidentiality and informed consent. | `question:m1_intro_005`, `question:m1_intro_004`, `question:m1_intro_006` | Clarifies same-topic professional-frame cluster. |
| `vvedenie_v_professiyu` | `informed_consent` | `confusable_with` | No close distractor metadata. | Linked to professional boundary and confidentiality. | `question:m1_intro_006`, `question:m1_intro_005`, `question:m1_intro_004` | Clarifies ethics/professional-frame cluster. |
| `vvedenie_v_professiyu` | `client_autonomy` | `confusable_with` | No close distractor metadata. | Linked to client-centeredness. | `question:m1_intro_008`, `question:m1_intro_009` | Both concern client subjectivity but differ in emphasis. |
| `vvedenie_v_professiyu` | `client_centeredness` | `confusable_with` | No close distractor metadata. | Linked to client autonomy. | `question:m1_intro_009`, `question:m1_intro_008` | Same-topic stance distinction. |
| `vvedenie_v_professiyu` | `empathy` | `confusable_with` | No close distractor metadata. | Linked to active listening. | `question:m1_intro_010`, `question:m1_intro_011` | Related contact skills can be close distractors. |
| `vvedenie_v_professiyu` | `active_listening` | `confusable_with` | No close distractor metadata. | Linked to empathy. | `question:m1_intro_011`, `question:m1_intro_010` | Distinguishes technique from understanding stance. |
| `obschaya_psihologiya` | `scientific_hypothesis` | `confusable_with` | No close distractor metadata. | Linked to experiment. | `question:m1_gp_002`, `question:m1_gp_003` | Hypothesis/procedure distinction. |
| `obschaya_psihologiya` | `experiment` | `confusable_with` | No close distractor metadata. | Linked to scientific hypothesis. | `question:m1_gp_003`, `question:m1_gp_002` | Procedure/assumption contrast. |
| `obschaya_psihologiya` | `sensation` | `confusable_with` | No close distractor metadata. | Linked to perception. | `question:m1_gp_005`, `question:m1_gp_006` | Classic neighboring concepts. |
| `obschaya_psihologiya` | `perception` | `confusable_with` | No close distractor metadata. | Linked to sensation. | `question:m1_gp_006`, `question:m1_gp_005` | Classic neighboring concepts. |
| `obschaya_psihologiya` | `attention` | `confusable_with` | No close distractor metadata. | Linked to attention stability. | `question:m1_gp_007`, `question:m1_gp_011` | General process vs property of sustained attention. |
| `obschaya_psihologiya` | `attention_stability` | `confusable_with` | No close distractor metadata. | Linked to attention. | `question:m1_gp_011`, `question:m1_gp_007` | Specific attention property vs broad process. |
| `fiziologiya_cheloveka` | `dendrites` | `confusable_with` | No close distractor metadata. | Linked to axon. | `question:m1_phys_002`, `question:m1_phys_003` | Neuron outgrowth functions contrast. |
| `fiziologiya_cheloveka` | `axon` | `confusable_with` | No close distractor metadata. | Linked to dendrites. | `question:m1_phys_003`, `question:m1_phys_002` | Neuron outgrowth functions contrast. |
| `fiziologiya_cheloveka` | `reflex_principle` | `confusable_with` | No close distractor metadata. | Linked to reflex. | `question:m1_phys_007`, `question:m1_phys_012` | Principle vs specific response. |
| `fiziologiya_cheloveka` | `central_nervous_system` | `confusable_with` | No close distractor metadata. | Linked to peripheral nervous system. | `question:m1_phys_009`, `question:m1_phys_010` | Anatomical system contrast. |
| `fiziologiya_cheloveka` | `peripheral_nervous_system` | `confusable_with` | No close distractor metadata. | Linked to central nervous system. | `question:m1_phys_010`, `question:m1_phys_009` | Anatomical system contrast. |
| `fiziologiya_cheloveka` | `reflex` | `confusable_with` | No close distractor metadata. | Linked to reflex principle. | `question:m1_phys_012`, `question:m1_phys_007` | Specific response vs explanatory principle. |
| `fiziologiya_vnd` | `unconditioned_reflex` | `confusable_with` | No close distractor metadata. | Linked to conditioned reflex. | `question:m1_vnd_003`, `question:m1_vnd_004` | Learned vs innate reflex contrast. |
| `fiziologiya_vnd` | `conditioned_reflex` | `confusable_with` | No close distractor metadata. | Linked to unconditioned reflex. | `question:m1_vnd_004`, `question:m1_vnd_003` | Learned vs innate reflex contrast. |
| `fiziologiya_vnd` | `excitation_and_inhibition` | `confusable_with` | No close distractor metadata. | Linked to inhibition and balance. | `question:m1_vnd_008`, `question:m1_vnd_009`, `question:m1_vnd_010` | VND process cluster. |
| `fiziologiya_vnd` | `inhibition` | `confusable_with` | No close distractor metadata. | Linked to excitation/inhibition and balance. | `question:m1_vnd_009`, `question:m1_vnd_008`, `question:m1_vnd_010` | VND process cluster. |
| `fiziologiya_vnd` | `balance_of_processes` | `confusable_with` | No close distractor metadata. | Linked to excitation/inhibition and inhibition. | `question:m1_vnd_010`, `question:m1_vnd_008`, `question:m1_vnd_009` | VND process cluster. |
| `fiziologiya_vnd` | `type_of_higher_nervous_activity` | `aliases` | No aliases. | Added full and abbreviated VND aliases. | `question:m1_vnd_011` | Improves recognition of abbreviation/full term. |
| `psihofiziologiya` | `psyf_neuron` | `confusable_with` | No close distractor metadata. | Linked to dendrites and synapse. | `question:m1_psyf_001`, `question:m1_psyf_002`, `question:m1_psyf_003` | Cell vs parts/contact cluster. |
| `psihofiziologiya` | `psyf_dendrites` | `confusable_with` | No close distractor metadata. | Linked to neuron and synapse. | `question:m1_psyf_002`, `question:m1_psyf_001`, `question:m1_psyf_003` | Neuron-structure cluster. |
| `psihofiziologiya` | `psyf_synapse` | `confusable_with` | No close distractor metadata. | Linked to neuron and chemical synapse. | `question:m1_psyf_003`, `question:m1_psyf_001`, `question:m1_psyf_004` | General contact vs transmission subtype. |
| `psihofiziologiya` | `chemical_synapse` | `confusable_with` | No close distractor metadata. | Linked to synapse. | `question:m1_psyf_004`, `question:m1_psyf_003` | Transmission subtype vs general contact. |
| `psihofiziologiya` | `inhibition_attention` | `confusable_with` | No close distractor metadata. | Linked to filtering and limited resource. | `question:m1_psyf_009`, `question:m1_psyf_011`, `question:m1_psyf_012` | Attention-control cluster. |
| `psihofiziologiya` | `limited_attention_resource` | `confusable_with` | No close distractor metadata. | Linked to filtering and inhibition. | `question:m1_psyf_011`, `question:m1_psyf_012`, `question:m1_psyf_009` | Attention-control cluster. |
| `psihofiziologiya` | `attention_filtering` | `confusable_with` | No close distractor metadata. | Linked to inhibition and limited resource. | `question:m1_psyf_012`, `question:m1_psyf_009`, `question:m1_psyf_011` | Attention-control cluster. |
| `osnovy_eksperimentalnoy_psihologii` | `exp_psych_operational_definition` | `confusable_with` | No close distractor metadata. | Linked to hypothesis. | `question:m2_exp_001`, `question:m2_exp_017` | Construct/procedure vs testable assumption. |
| `osnovy_eksperimentalnoy_psihologii` | `exp_psych_hypothesis` | `confusable_with` | No close distractor metadata. | Linked to operational definition. | `question:m2_exp_017`, `question:m2_exp_001` | Testable assumption vs operationalization. |
| `osnovy_eksperimentalnoy_psihologii` | `exp_psych_hindsight` | `aliases` | Limited aliases. | Added effect and retrospective-reevaluation aliases. | `question:m2_exp_019` | Improves search/recognition without changing meaning. |
| `osnovy_eksperimentalnoy_psihologii` | `exp_psych_confounding_variable` | `confusable_with` | Linked only to internal validity. | Also linked to alternative explanation. | `question:m2_exp_020`, `question:m2_exp_021`, `question:m2_exp_006`, `question:m2_exp_008` | Confound and alternative explanation can both threaten causal conclusion. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_qualitative_methods` | `definition`, `short_definition` | Topic-label-style wording. | Concept wording focused on meaning, context, experience, and quantitative-method contrast. | `supplied_snippet:practice10:qualitative_methods_intro` | Removes placeholder feel while preserving snippet-limited provenance. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_case_study` | `term`, `aliases` | Display term included longer mixed phrase; aliases had overlap. | Shorter mixed display; aliases preserve individual-case and case-study forms. | `supplied_snippet:practice10:case_study` | Normalizes Russian/English display without removing provenance. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_phenomenological_openness` | `short_definition`, `confusable_with` | Short definition overlapped with position/subject terms; linked only to reflection. | Short definition emphasizes not replacing another's experience with a ready-made scheme; links to position/subject terms. | `supplied_snippet:practice10:phenomenological_openness` | Improves four-option distinctiveness. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_subject_approach` | `confusable_with` | Linked only to openness. | Also linked to position of not knowing. | `supplied_snippet:practice10:subject_approach` | Same-topic stance cluster. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_position_of_not_knowing` | `confusable_with` | Linked only to openness. | Also linked to subject approach. | `supplied_snippet:practice10:position_of_not_knowing` | Same-topic stance cluster. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_double_attention` | `confusable_with` | Linked only to methodological reflection. | Also linked to method as instrument. | `supplied_snippet:practice10:double_attention` | Method/contact cluster. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_researcher_bias` | `definition` | Used English `bias` inside Russian prose. | Uses Russian term `предвзятость исследователя`. | `supplied_snippet:practice10:researcher_bias` | Terminology consistency and readability. |
| `kachestvennye_metody_issledovaniya` | `qual_methods_method_as_instrument` | `confusable_with` | Linked only to double attention. | Also linked to methodological reflection. | `supplied_snippet:practice10:method_as_instrument` | Method/contact/reflection cluster. |
| `psychological_consulting` | `complaint` | `confusable_with` | No close distractor metadata. | Linked to client request. | `question:m3_psychological_consulting_004`, `question:m3_psychological_consulting_005` | Initial complaint vs formulated request. |
| `psychological_consulting` | `client_request` | `confusable_with` | No close distractor metadata. | Linked to complaint. | `question:m3_psychological_consulting_005`, `question:m3_psychological_consulting_004` | Initial complaint vs formulated request. |
| `psychological_consulting` | `reflective_listening` | `confusable_with` | No close distractor metadata. | Linked to reflection of feelings and open question. | `question:m3_psychological_consulting_006`, `question:m3_psychological_consulting_013`, `question:m3_psychological_consulting_007` | Consulting-skill cluster. |
| `psychological_consulting` | `open_question` | `confusable_with` | No close distractor metadata. | Linked to reflective listening. | `question:m3_psychological_consulting_007`, `question:m3_psychological_consulting_006` | Questioning vs listening technique. |
| `psychological_consulting` | `therapeutic_contract` | `confusable_with` | No close distractor metadata. | Linked to rapport. | `question:m3_psychological_consulting_008`, `question:m3_psychological_consulting_009` | Formal agreement vs relational trust. |
| `psychological_consulting` | `rapport` | `confusable_with` | No close distractor metadata. | Linked to therapeutic contract. | `question:m3_psychological_consulting_009`, `question:m3_psychological_consulting_008` | Relational trust vs formal agreement. |
| `psychological_consulting` | `reflection_of_feelings` | `confusable_with` | No close distractor metadata. | Linked to reflective listening. | `question:m3_psychological_consulting_013`, `question:m3_psychological_consulting_006` | Specific skill vs broader listening set. |

## 4. Cross-topic findings

- Duplicate terms: `Нейрон`, `Дендриты`, and `Синапс` appear in both physiology-human and psychophysiology contexts. This is intentional because the active topics use different question categories and the entries are scoped by topic.
- Duplicate short definitions: none remain within a topic after normalized comparison.
- Close distractor risks: the strongest clusters are qualitative-methods stance/process terms, experimental-psychology causal-validity terms, consulting complaint/request and listening terms, and attention/neuron clusters in Module 1. This pass records those risks through same-topic `confusable_with` metadata rather than changing quiz-generation behavior.
- Mixed Russian/English display conventions: `Case study / анализ случая` remains intentionally bilingual because the repository glossary already used the English term. `Хиндсайт` remains Russian transliteration with aliases; no external-source claim is made.
- Source/provenance gaps: all `question:*` references resolve to approved questions in the same active category. `supplied_snippet:*` entries remain local provenance markers and are not elevated to original-source proof.
- Concepts appearing in more than one topic: basic neural-structure terms intentionally appear in both `fiziologiya_cheloveka` and `psihofiziologiya`; this supports topic-local quizzes and does not create same-topic duplicates.

## 5. Explicit limitations

- This is repository-evidence alignment, not original-source-pack certification.
- Entries using `supplied_snippet:*` remain provenance-limited; no question source was invented for them.
- The pass did not edit `content/questions/**/*.json` and did not change question IDs, text, answers, explanations, categories, or question `source_ref` values.
- Unresolved semantic questions remain for later original-source or SME review, especially where course terminology may prefer a different Russian/English display convention.

## 6. Next recommendation

Do not run another small polish PR by default. The next meaningful glossary content step should be a future source-backed alignment pass only when original source packs or SME review are available, unless a concrete runtime/data-integrity issue is found first.
