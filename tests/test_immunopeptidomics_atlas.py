from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branches.immunopeptidomics_atlas.atlas_parser import load_atlas_ligands, load_candidates
from branches.immunopeptidomics_atlas.differential_signature import analyze_signature
from branches.immunopeptidomics_atlas.evidence_ingestion import validate_evidence_schema
from branches.immunopeptidomics_atlas.hla_ligand_normalizer import normalize_hla
from branches.immunopeptidomics_atlas.peptide_matcher import match_candidates
from branches.immunopeptidomics_atlas.report import write_reports


EXAMPLES = ROOT / "branches" / "immunopeptidomics_atlas" / "examples"


class ImmunopeptidomicsAtlasTests(unittest.TestCase):
    def test_hla_normalization(self) -> None:
        self.assertEqual(normalize_hla("A0201"), "HLA-A*02:01")
        self.assertEqual(normalize_hla("HLA-A*02:01"), "HLA-A*02:01")
        self.assertEqual(normalize_hla("A0301"), "HLA-A*03:01")

    def test_matching_and_signature(self) -> None:
        candidates = load_candidates(EXAMPLES / "synthetic_candidates.csv")
        atlas = load_atlas_ligands(EXAMPLES / "synthetic_atlas_ligands.csv")
        matches = match_candidates(candidates, atlas)
        self.assertEqual(len(matches), 3)
        self.assertTrue(matches[0]["EXACT_MATCH_ANY_ATLAS"])
        analysis = analyze_signature(candidates, atlas)
        self.assertEqual(analysis["candidate_count"], 3)
        self.assertIn("candidate_rows", analysis)
        self.assertTrue(all(row["REQUIRES_APA_IMMUNOPEPTIDOMICS"]
                            for row in analysis["candidate_rows"]))

    def test_privacy_schema_blocks_private_columns(self) -> None:
        verdict = validate_evidence_schema([{
            "sample_id": "S1",
            "patient_id_anonymized": "P1",
            "tissue_type": "APA",
            "CYP11B2_status": "positive",
            "HLA_type": "HLA-A*02:01",
            "gene_mutation": "synthetic",
            "peptide_sequence": "ALYSMNPQR",
            "source_protein": "synthetic",
            "uniprot_id": "P00001",
            "hla_class": "MHC-I",
            "hla_allele": "HLA-A*02:01",
            "ms_confidence": "synthetic",
            "dataset_id": "D1",
            "patient_name": "forbidden",
        }])
        self.assertFalse(verdict["ok"])
        self.assertIn("patient_name", verdict["forbidden_columns"])

    def test_report_writes_outputs(self) -> None:
        candidates = load_candidates(EXAMPLES / "synthetic_candidates.csv")
        atlas = load_atlas_ligands(EXAMPLES / "synthetic_atlas_ligands.csv")
        analysis = analyze_signature(candidates, atlas)
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_reports(analysis, tmp)
            self.assertTrue(Path(paths["json"]).exists())
            self.assertTrue(Path(paths["csv"]).exists())
            self.assertTrue(Path(paths["html"]).exists())


if __name__ == "__main__":
    unittest.main()
