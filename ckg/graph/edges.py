from enum import Enum


class EdgeType(str, Enum):
    # C4 structural
    USES = "USES"
    DEPENDS_ON = "DEPENDS_ON"
    COMMUNICATES_WITH = "COMMUNICATES_WITH"
    HOSTED_IN = "HOSTED_IN"
    CONTAINS = "CONTAINS"

    # Code relationships
    CALLS = "CALLS"
    IMPORTS = "IMPORTS"
    INHERITS = "INHERITS"
    EXPOSES = "EXPOSES"
    VALIDATES = "VALIDATES"
    REFERENCES = "REFERENCES"
    IMPLEMENTS = "IMPLEMENTS"

    # Decision record
    SHAPED_BY = "SHAPED_BY"
    DRIVES = "DRIVES"
    SUPERSEDES = "SUPERSEDES"

    # NOTE: MODIFIED_IN, RETIRED_IN, and RELEASED_IN are NOT stored in the
    # edges table. They are derived at query time from node_history and releases.
