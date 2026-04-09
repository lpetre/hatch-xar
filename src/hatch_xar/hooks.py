from hatchling.plugin import hookimpl

from .builder import XarBuilder


@hookimpl
def hatch_register_builder():
    return XarBuilder
