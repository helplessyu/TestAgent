"""Export the real compiled graph without invoking any node or service."""
import argparse
from pathlib import Path

from workflow.graph import build_graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'artifacts/graph-v1.mmd')
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(build_graph(None).get_graph().draw_mermaid(), encoding='utf-8')
    print(args.output.resolve())


if __name__ == '__main__':
    main()
