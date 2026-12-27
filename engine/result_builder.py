from datetime import datetime, timezone


class AnalysisResultBuilder:

    def __init__(
        self,
        source_code,
        tree,
        results,
        execution_order
    ):

        self.source_code = source_code
        self.tree = tree
        self.results = results
        self.execution_order = execution_order

    # --------------------------------------------------
    # BUILD UNIFIED RESULT
    # --------------------------------------------------

    def build(self):

        return {

            "source": {
                "filename": None,
                "code": self.source_code,
                "line_count": len(self.source_code.splitlines())
            },

            "structure": self.results["structure"],

            "data_flow": self.results["data_flow"],

            "interprocedural": self.results["interprocedural"],

            "points_to": self.results["points_to"],

            "object_mutations": self.results["object_mutations"],

            "advanced_data_flow": self.results["advanced_data_flow"],

            "control_flow": self.results["control_flow"],

            "complexity": self.results["complexity"],

            "cfg": self.results["cfg"],

            "cfg_data_flow": self.results["cfg_data_flow"],

            "control_dependencies": self.results["control_dependencies"],

            "program_slicing": self.results["program_slicing"],

            "quality": self.results["quality"],

            "metadata": {
                "analysis_status": "completed",
                "analyzers_executed": len(self.execution_order),
                "execution_order": list(self.execution_order),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }