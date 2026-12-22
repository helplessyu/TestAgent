"""Application API probing is provided only by an explicitly selected adapter."""
from adapters import get_platform


def APIProbe(environment, context):
    return get_platform(environment).create_api_probe(environment, context)
