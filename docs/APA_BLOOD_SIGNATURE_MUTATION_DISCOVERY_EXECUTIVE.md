# APA blood/urine/saliva signature -> mutation discovery — executive

> Pipeline reproducible para DESCUBRIR firmas no invasivas y validarlas contra FFPE/tejido. NO promete detectar la mutacion exacta desde esteroides. Sin dosis/uso humano/vector; no GREEN.

mode=supervised · n=120 · generated_features=25 · tissue_labels=True · medication_confounded=True

**Honest rules:** steroids/dynamic/CT -> probability only; EXACT only from molecular ddPCR/NGS/sEV (research-only until clinical/tissue validation); germline != somatic; no labels -> EXPLORATORY_ONLY; <50/class -> SMALL_N_WARNING; a negative does NOT exclude; no score enables therapy. Optional deps: xgboost=False lightgbm=False shap=False parquet=no.
