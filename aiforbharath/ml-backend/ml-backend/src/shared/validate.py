from jsonschema import Draft7Validator

def validate_json(instance: dict, schema: dict) -> list[str]:
    v = Draft7Validator(schema)
    errors = sorted(v.iter_errors(instance), key=lambda e: e.path)
    return [e.message for e in errors]

def must_validate(instance: dict, schema: dict):
    errs = validate_json(instance, schema)
    if errs:
        raise ValueError("Schema validation failed: " + "; ".join(errs[:5]))