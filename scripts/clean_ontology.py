"""Clean the authors' text-learned ontology with fixed rules (README section 4.3).

Rules, fixed before any run:
  1. Drop properties whose local name matches Relation<N>.
  2. Merge namespaces: an element is identified by its local name only (':' and 'ns1:' collapse).
  3. Keep classes (owl:Class / rdfs:Class) that are not also typed owl:NamedIndividual,
     and object properties (owl:ObjectProperty / rdf:Property). Drop individuals and datatype properties.

Output is a minimal Turtle file that the authors' extract_local_names() reads unchanged, plus counts.

Usage (lab container): python3 scripts/clean_ontology.py --src <learned.ttl> --out <clean.ttl>
"""
import json
import re
import sys
from pathlib import Path

from rdflib import RDF, RDFS, OWL, Graph, Namespace

ROOT = Path(__file__).resolve().parent.parent
_args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
if not {"--src", "--out"} <= _args.keys():
    raise SystemExit("usage: clean_ontology.py --src <learned.ttl> --out <clean.ttl>")
SRC = Path(_args["--src"]).resolve()
OUT = Path(_args["--out"]).resolve()
COUNTS = OUT.with_name(OUT.stem + "_counts.json")
NS = Namespace("http://example.org/ontology-clean#")  # only local names are used downstream
RELATION_N = re.compile(r"^Relation\d+$")


def local(uri) -> str:
    s = str(uri)
    return s.split("#")[-1] if "#" in s else s.rsplit("/", 1)[-1]


def main() -> None:
    g = Graph()
    g.parse(SRC, format="turtle")

    individuals = {local(s) for s in g.subjects(RDF.type, OWL.NamedIndividual)}
    class_uris = set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, RDFS.Class))
    prop_uris = set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, RDF.Property))
    datatype_uris = set(g.subjects(RDF.type, OWL.DatatypeProperty))

    raw_classes = sorted(local(u) for u in class_uris)
    raw_props = sorted(local(u) for u in prop_uris)

    classes = sorted({c for c in raw_classes if c and c not in individuals})
    props = sorted({p for p in raw_props if p and not RELATION_N.match(p)})

    out = Graph()
    out.bind("", NS)
    for c in classes:
        out.add((NS[c], RDF.type, OWL.Class))
    for p in props:
        out.add((NS[p], RDF.type, OWL.ObjectProperty))
    out.serialize(OUT, format="turtle")

    counts = {
        "source": str(SRC.relative_to(ROOT)),
        "before": {"class_uris": len(class_uris), "class_local_names": len(set(raw_classes)),
                   "object_property_uris": len(prop_uris), "object_property_local_names": len(set(raw_props)),
                   "datatype_properties": len(datatype_uris), "named_individuals": len(individuals)},
        "dropped": {"classes_that_are_individuals": len(set(raw_classes) - set(classes)),
                    "relation_n_properties": sum(1 for p in set(raw_props) if RELATION_N.match(p))},
        "after": {"classes": len(classes), "object_properties": len(props)},
        "classes": classes,
        "object_properties": props,
    }
    COUNTS.write_text(json.dumps(counts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: counts[k] for k in ("before", "dropped", "after")}, indent=2))


if __name__ == "__main__":
    main()
