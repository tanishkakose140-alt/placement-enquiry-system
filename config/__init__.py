"""Project initialization for Placement Enquiry System."""

import sys


def _apply_python314_django42_compat():
    """
    Django 4.2's BaseContext.__copy__ uses copy(super()), which raises AttributeError
    on Python 3.14+. Apply the upstream-equivalent shallow-copy fix when needed.
    """
    if sys.version_info < (3, 14):
        return

    import django
    if django.VERSION >= (5, 0):
        return

    from django.template.context import BaseContext

    def _base_context_copy(self):
        duplicate = self.__class__.__new__(self.__class__)
        duplicate.__dict__ = self.__dict__.copy()
        duplicate.dicts = self.dicts[:]
        return duplicate

    BaseContext.__copy__ = _base_context_copy


_apply_python314_django42_compat()
