from enum import Enum


class NodeType(str, Enum):
    # Code structure
    MODULE = "module"
    FILE = "file"
    CLASS = "class"
    FUNCTION = "function"
    ENDPOINT = "endpoint"
    CONSTANT = "constant"
    VARIABLE = "variable"

    # Dependencies
    LIBRARY = "library"
    CONFIG = "config"
    EXTERNAL_SERVICE = "external_service"

    # Domain
    TASK = "task"
    BUSINESS_OBJECT = "business_object"

    # Data
    TABLE = "table"
    VIEW = "view"
    MIGRATION = "migration"

    # Meta
    DECISION_RECORD = "decision_record"
    RELEASE = "release"

    # C4 structural
    SYSTEM = "system"
    ACTOR = "actor"
    CONTAINER = "container"
    COMPONENT = "component"
