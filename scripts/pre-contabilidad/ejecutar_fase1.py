#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Punto de entrada de la auditoría segura Fase 1."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
runpy.run_path(str(HERE / "auditoria_fase1.py"), run_name="__main__")
