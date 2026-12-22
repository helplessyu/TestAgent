"""Explicit preprocessing, private resource service and stage④ entry points."""
from cli import parse_options


def main() -> int:
    options = parse_options()
    if options.command == 'preprocess':
        from workflow.preprocess import preprocess
        return preprocess(options)
    if options.command == 'serve':
        from runtime.resource_http import serve
        return serve(options)
    from runtime.stage_four import execute
    return execute(options)


if __name__ == '__main__':
    raise SystemExit(main())
