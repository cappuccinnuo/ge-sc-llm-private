"""Faithful reproduction of MANDO-HGT (MSR 2023) from its released code and sources.

Layers: config (pins) -> sources (fetch, verify inputs) -> graphs (build, verify graphs)
-> training (upstream protocol, reports). upstream/ holds the authors' code, unmodified.
"""
