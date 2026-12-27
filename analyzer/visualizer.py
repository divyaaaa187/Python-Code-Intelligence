from graphviz import Digraph
from pathlib import Path
import textwrap


class CFGVisualizer:

    def __init__(self):

        self.output_directory = Path("outputs/cfg")
        self.output_directory.mkdir(parents=True, exist_ok=True)

    # -----------------------------------------
    # NODE STYLING
    # -----------------------------------------

    def get_node_style(self, statement):

        statement = statement.strip()

        if statement == "END":
            return {
                "shape": "oval",
                "style": "filled",
                "fillcolor": "#BBF7D0",
                "color": "#15803D"
            }

        if statement.startswith("IF:"):
            return {
                "shape": "diamond",
                "style": "filled",
                "fillcolor": "#DBEAFE",
                "color": "#2563EB"
            }

        if statement.startswith("FOR:"):
            return {
                "shape": "diamond",
                "style": "filled",
                "fillcolor": "#E0E7FF",
                "color": "#4F46E5"
            }

        if statement.startswith("WHILE:"):
            return {
                "shape": "diamond",
                "style": "filled",
                "fillcolor": "#CFFAFE",
                "color": "#0891B2"
            }

        if statement.startswith("RETURN:"):
            return {
                "shape": "parallelogram",
                "style": "filled",
                "fillcolor": "#FEF3C7",
                "color": "#D97706"
            }

        if statement == "BREAK":
            return {
                "shape": "hexagon",
                "style": "filled",
                "fillcolor": "#FCE7F3",
                "color": "#DB2777"
            }

        if statement == "CONTINUE":
            return {
                "shape": "hexagon",
                "style": "filled",
                "fillcolor": "#F3E8FF",
                "color": "#9333EA"
            }

        return {
            "shape": "box",
            "style": "rounded,filled",
            "fillcolor": "#F1F5F9",
            "color": "#64748B"
        }

    # -----------------------------------------
    # FORMAT NODE LABELS
    # -----------------------------------------

    def format_label(self, block_id, statement):

        wrapped_statement = textwrap.fill(
            statement,
            width=28
        )

        return f"{block_id}\n{wrapped_statement}"

    # -----------------------------------------
    # CREATE GRAPH
    # -----------------------------------------

    def visualize(self, cfg, graph_name="CFG", direction="TB"):

        dot = Digraph(
            name=graph_name,
            format="png"
        )

        # Graph settings
        dot.attr(
            rankdir=direction,
            bgcolor="#FFFFFF",
            pad="0.4",
            nodesep="0.7",
            ranksep="1.0",
            splines="ortho",
            dpi="180",
            label=graph_name.replace("_", " ").upper(),
            labelloc="t",
            fontsize="22",
            fontname="Arial Bold"
        )

        # Node settings
        dot.attr(
            "node",
            fontname="Arial",
            fontsize="12",
            penwidth="1.5",
            margin="0.22,0.15"
        )

        # Edge settings
        dot.attr(
            "edge",
            fontname="Arial",
            fontsize="10",
            color="#475569",
            fontcolor="#334155",
            penwidth="1.2",
            arrowsize="0.8"
        )

        nodes = cfg["nodes"]

        # -------------------------------------
        # CREATE NODES
        # -------------------------------------

        for block_id, block_data in nodes.items():

            statement = block_data["statement"]

            style = self.get_node_style(statement)

            label = self.format_label(
                block_id,
                statement
            )

            dot.node(
                block_id,
                label=label,
                **style
            )

        # -------------------------------------
        # CREATE EDGES
        # -------------------------------------

        for block_id, block_data in nodes.items():

            for edge in block_data["successors"]:

                target = edge["target"]

                if target not in nodes:
                    continue

                branch = edge.get("branch", "")

                dot.edge(
                    block_id,
                    target,
                    label=branch
                )

        # -------------------------------------
        # SAVE GRAPH
        # -------------------------------------

        output_path = self.output_directory / graph_name

        try:

            rendered_path = dot.render(
                filename=str(output_path),
                cleanup=True
            )

            print(
                f"CFG visualization saved: {rendered_path}"
            )

            return rendered_path

        except Exception as error:

            print(f"Graphviz rendering failed: {error}")

            return None

    # -----------------------------------------
    # VISUALIZE ENTIRE PROGRAM
    # -----------------------------------------

    def visualize_program(self, cfg_results):

        # Main program: vertical layout
        self.visualize(
            cfg_results["main"],
            "main_program",
            direction="TB"
        )

        # Individual functions: horizontal layout
        for function_name, function_graph in cfg_results["functions"].items():

            safe_name = "".join(
                char if char.isalnum() or char in "_-" else "_"
                for char in function_name
            )

            self.visualize(
                function_graph,
                f"function_{safe_name}",
                direction="TB"
            )