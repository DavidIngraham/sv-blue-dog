"""Generate standalone records with a stock OpenSysML service."""
import argparse
from pathlib import Path
from opensysml import Connection
from .dataclasses import generate_source


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--definition', action='append')
    parser.add_argument('-o', '--output', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    with Connection(require_capabilities=('parse_sources', 'type_facts', 'symbol_members')) as connection:
        model = connection.parse_sources(args.sources, strict=True)
        source = generate_source(model, [p.read_text(encoding='utf-8') for p in args.sources], selected=args.definition)
    if args.check:
        return int(not args.output.exists() or args.output.read_text(encoding='utf-8') != source)
    args.output.write_text(source, encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
