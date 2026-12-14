"""Comprobación rápida del entorno de automatic_alignment.

No crea una columna ni adquiere imágenes. Verifica las dependencias Python,
el harness oficial ``mlm3.column_oracle`` y el modelo público de EDMORE.
"""
from __future__ import annotations

import importlib
import sys


PACKAGES = ("numpy", "scipy", "numba", "yaml", "h5py", "matplotlib", "pytest")


def main() -> None:
    print(f"Python {sys.version.split()[0]}: {sys.executable}")
    for name in PACKAGES:
        module = importlib.import_module(name)
        print(f"  {name:12s} {getattr(module, '__version__', 'OK')}")

    from mlm3 import _emtwin
    from mlm3.column_oracle import ColumnOracle
    from mlm3.column_oracle.identifiability import NominalModel, default_design, fisher
    from mlm3.column_oracle.score import score

    emtwin = _emtwin.load()
    print(f"  emtwin       {getattr(emtwin, '__version__', 'OK')}")
    print(f"  ColumnOracle {ColumnOracle.__module__}")
    print(f"  Diseños      L1={len(default_design('L1'))}, "
          f"L2={len(default_design('L2'))}, L3={len(default_design('L3'))}")
    print(f"  API solver   NominalModel={NominalModel.__name__}, "
          f"fisher={fisher.__name__}, score={score.__name__}")
    print("Entorno verificado correctamente.")


if __name__ == "__main__":
    main()
