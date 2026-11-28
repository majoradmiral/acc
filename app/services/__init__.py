"""Application services: load, call domain logic, persist, and orchestrate.

The API layer delegates to these modules. They may use db, adapters and the
pipeline, but domain modules never import back into this package.
"""
