"""Só busca e guarda os textos crus, sem inteligência artificial e sem mexer no site.

    python scripts/coletar.py          -> de ontem até hoje
    python scripts/coletar.py 5        -> dos últimos 5 dias

O resultado fica em dados/coleta.json.
"""
import json
import sys
from datetime import timedelta
from pathlib import Path

from fontes import FONTES, coletar_tudo, hoje

if __name__ == "__main__":
    dias = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    desde = hoje() - timedelta(days=dias)
    itens, _, falhas = coletar_tudo({nome: desde for nome in FONTES})
    destino = Path(__file__).resolve().parent.parent / "dados" / "coleta.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps({"desde": desde.isoformat(), "falhas": falhas, "itens": itens},
                                  ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(itens)} textos guardados em {destino}")
