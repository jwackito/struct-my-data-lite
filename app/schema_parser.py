import ast
from typing import Any

SIMPLE_TYPES = {"str", "int", "float", "bool", "date", "datetime"}
LIST_SIMPLE_TYPES = {
    "List[str]",
    "List[int]",
    "List[float]",
    "List[bool]",
    "List[date]",
    "List[datetime]",
}
TYPE_MAP = {
    "str": "str",
    "int": "int",
    "float": "float",
    "bool": "bool",
    "date": "date",
    "datetime": "datetime",
    "List[str]": "List[str]",
    "List[float]": "List[float]",
    "List[int]": "List[int]",
    "List[bool]": "List[bool]",
    "List[date]": "List[date]",
    "List[datetime]": "List[datetime]",
}


def parse_schema(code: str, strict: bool = False) -> dict[str, Any]:
    tree = ast.parse(code)
    classes = _collect_base_model_classes(tree)
    if not classes:
        raise ValueError("No BaseModel subclass found")

    root_cls = _find_root_class(classes)
    class_map = {c.name: c for c in classes}

    fields = _parse_class_fields(root_cls, class_map, strict=strict)
    return {"model_name": root_cls.name, "fields": fields}


def _find_root_class(classes: list[ast.ClassDef]) -> ast.ClassDef:
    """Return the model that no other model references.

    Builder-generated code declares nested models first and the root last, but
    hand-written code often declares the root first. Picking the last class (the
    original behaviour) then returns a nested model, so prefer the last model
    that no other model uses as a field type.
    """
    referenced: set[str] = set()
    for cls in classes:
        for node in cls.body:
            if isinstance(node, ast.AnnAssign):
                referenced |= _annotation_names(node.annotation)

    for cls in reversed(classes):
        if cls.name not in referenced:
            return cls
    return classes[-1]


def _annotation_names(node: ast.AST | None) -> set[str]:
    if node is None:
        return set()
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, ast.Attribute):
        return {node.attr}
    if isinstance(node, ast.Subscript):
        return _annotation_names(node.value) | _annotation_names(node.slice)
    if isinstance(node, ast.Tuple):
        names: set[str] = set()
        for elt in node.elts:
            names |= _annotation_names(elt)
        return names
    if isinstance(node, ast.BinOp):
        return _annotation_names(node.left) | _annotation_names(node.right)
    return set()


def _collect_base_model_classes(tree: ast.Module) -> list[ast.ClassDef]:
    classes = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ClassDef) and _is_base_model_subclass(node):
            classes.append(node)
    return classes


def _is_base_model_subclass(node: ast.ClassDef) -> bool:
    for base in node.bases:
        name = _get_name(base)
        if name == "BaseModel":
            return True
    return False


def _get_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _get_name(node.value)
    return ""


def _parse_class_fields(
    cls: ast.ClassDef,
    class_map: dict[str, ast.ClassDef],
    strict: bool = False,
) -> list[dict]:
    fields = []
    for node in cls.body:
        if not isinstance(node, ast.AnnAssign):
            continue
        if not isinstance(node.target, ast.Name):
            continue
        field = _parse_field(node, class_map, strict=strict)
        if field:
            fields.append(field)
    return fields


def _parse_field(
    node: ast.AnnAssign,
    class_map: dict[str, ast.ClassDef],
    strict: bool = False,
) -> dict | None:
    name = node.target.id
    builder_type, children, optional = _resolve_type(
        node.annotation, class_map, strict=strict
    )
    if builder_type is None:
        if strict:
            raise ValueError(f"Unsupported type for field '{name}'")
        return None

    description, default = _extract_description_and_default(node.value, builder_type)
    result = {
        "name": name,
        "type": builder_type,
        "description": description,
        "optional": optional,
        "default": default,
    }
    if children:
        result["children"] = children
    return result


def _normalize_annotation(ann_str: str) -> str:
    if ann_str.startswith("typing."):
        ann_str = ann_str[len("typing.") :]
    if ann_str.startswith("list[") and ann_str.endswith("]"):
        ann_str = "List[" + ann_str[5:]
    return ann_str


def _strip_optional(ann_str: str, strict: bool = False) -> tuple[str, bool]:
    optional = False
    while True:
        ann_str = _normalize_annotation(ann_str)
        if ann_str.startswith("Optional[") and ann_str.endswith("]"):
            optional = True
            ann_str = ann_str[9:-1]
            continue
        if "|" in ann_str:
            parts = [p.strip() for p in ann_str.split("|")]
            non_none = [p for p in parts if p != "None"]
            has_none = len(non_none) != len(parts)
            if has_none and len(non_none) == 1:
                optional = True
                ann_str = non_none[0]
                continue
            if strict:
                raise ValueError("Only union with None is allowed")
        break
    return ann_str, optional


def _resolve_type(
    annotation: ast.AST | None,
    class_map: dict[str, ast.ClassDef],
    strict: bool = False,
) -> tuple[str | None, list | None, bool]:
    if annotation is None:
        return "str", None, False

    ann_str = _ast_to_type_str(annotation)
    ann_str, optional = _strip_optional(ann_str, strict=strict)
    ann_str = _normalize_annotation(ann_str)

    if ann_str in SIMPLE_TYPES:
        return ann_str, None, optional

    if ann_str in LIST_SIMPLE_TYPES:
        return ann_str, None, optional

    if ann_str in ("Any", "dict", "Dict"):
        if strict:
            return None, None, optional
        return "str", None, optional

    if ann_str.startswith("List[") and ann_str.endswith("]"):
        inner = ann_str[5:-1]
        if inner in class_map:
            children = _parse_class_fields(class_map[inner], class_map, strict=strict)
            return "List[Object]", children, optional
        if strict:
            return None, None, optional
        return "List[str]", None, optional

    if ann_str in class_map:
        children = _parse_class_fields(class_map[ann_str], class_map, strict=strict)
        return "Object", children, optional

    if strict:
        return None, None, optional
    return "str", None, optional


def _extract_description_and_default(value: ast.AST | None, builder_type: str) -> tuple[str, str]:
    if value is None:
        return "", ""
    if isinstance(value, ast.Call) and _get_name(value.func) == "Field":
        description = ""
        default = ""
        for kw in value.keywords:
            if kw.arg == "description":
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    description = kw.value.value
            elif kw.arg == "default":
                default = _const_to_default(kw.value)
        return description, default
    return "", _const_to_default(value)


def _const_to_default(node: ast.AST) -> str:
    if isinstance(node, ast.Constant):
        v = node.value
        if v is None:
            return ""
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return str(v)
        if isinstance(v, str):
            return v
    return ""


def _ast_to_type_str(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_ast_to_type_str(node.value)}.{node.attr}"
    if isinstance(node, ast.Subscript):
        value = _ast_to_type_str(node.value)
        slice_str = _ast_to_type_str(node.slice)
        return f"{value}[{slice_str}]"
    if isinstance(node, ast.Constant):
        return str(node.value)
    if isinstance(node, ast.Tuple):
        return ", ".join(_ast_to_type_str(e) for e in node.elts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return f"{_ast_to_type_str(node.left)} | {_ast_to_type_str(node.right)}"
    return ""
