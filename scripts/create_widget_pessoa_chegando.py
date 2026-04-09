#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cria widget 'Tempo de Vida - Pessoa Chegando' no Dashboard 127.
Tipo: Aging WIP (type=1) filtrado por type_id=430 no workflow 4779 do board 1620.
"""
import os
import sys
import json
import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
load_dotenv()

API_KEY  = os.getenv('BUSINESSMAP_API_KEY')
BASE_URL = 'https://aircompany.businessmap.io/api/v2'
DASH_ID  = 127
HEADERS  = {
    'apikey': API_KEY,
    'Accept': 'application/json',
    'Content-Type': 'application/json'
}

# -----------------------------------------------------------------------
# Configuração do widget Aging WIP filtrado por "Pessoa Chegando" (430)
# -----------------------------------------------------------------------
WIDGET_CONFIG = {
    "title": "Tempo de Vida - Pessoa Chegando",
    "description": (
        "Analise o tempo de vida (cycle time) de cada subtarefa do tipo "
        "Pessoa Chegando no fluxo de Onboarding. "
        "Pontos acima das linhas de percentil indicam itens que excedem o SLA esperado."
    ),
    "ui": {
        "size": "12",
        "state": "maximized",
        "image": "/application-v1203/resources/images/widgets/aging-wip.png",
        "height": "auto",
        "showSidebar": True
    },
    "widgetview": "agingWip",
    # searchquery: filtros aplicados ao scatter plot de aging/cycle time
    "searchquery": [
        {
            "command": "where",
            "field": {
                "fieldName": "workflowId",
                "fieldType": "compositeField",
                "fieldId": "",
                "dataType": "number"
            },
            "operator": "=",
            "value": 4779,
            "required": True,
            "constraints": {"boards": []}
        },
        {
            "command": "where",
            "field": "type",
            "operator": "=",
            "value": [430, ""],
            "required": False,
            "constraints": {"boards": [1620]}
        }
    ],
    # analytics_settings: controla visualizacao, percentis e alertas
    "analytics_settings": {
        "When.Formatter": "yyyy-mm-dd",
        "ShowLabels": True,
        "Animate": True,
        "Aging.showBrush": False,
        "Aging.temp.Rollup": "Calendar Day",
        "Aging.TimeUnit": "Calendar Day",
        "Aging/attrFilter/Priority": [],
        "Aging/attrFilter/Assignee": [],
        "Aging/attrFilter/Color": [],
        "Aging/attrFilter/Size": [],
        "Aging/attrFilter/Type": [],
        "Aging/attrFilter/Reporter": [],
        "Aging/attrFilter/Tags": [],
        "Aging/attrFilter/Columnname": [],
        "Aging/attrFilter/Lanename": [],
        "Aging/attrFilter/External Link": [],
        # stageFilter vazio = mostra todas as colunas do workflow
        "Aging/stageFilter": [],
        "Aging/stageFilter_selectedParents": [],
        "Aging/stageFilter_showAllColumns": True,
        "Aging/stageFilter_showCTFromOtherWorkflows": False,
        "Aging/stageFilter_showCTFromDeletedWorkflows": False,
        "Aging/stageFilter_showTimeFromDeletedColumns": False,
        "Aging/stageFilter_ignoreCTConfigForOtherWorkflows": False,
        "Aging.excludeTotalBlockedTime": False,
        "Aging.excludeBlockedInQueueColumns": False,
        "Aging/workdayFilter/workdays": {"firstWorkday": 1, "lastWorkday": 5},
        "Aging/workdayFilter/enabled": False,
        # Paleta semaforo: verde (ok) -> amarelo (atencao) -> vermelho (critico)
        "DarkAging.palette": "Green-Yellow-Red",
        "percentiles": [50, 70, 85, 95],
        # Percentis de IDADE (itens em progresso)
        "Aging.age.percentile50On": True,
        "Aging.age.percentile70On": True,
        "Aging.age.percentile85On": True,
        "Aging.age.percentile95On": True,
        "Aging.dotDefaultColor": "#34A97B",
        "Aging.dotsColor": {
            "attrName": "Type",
            "attrValues": [
                {"name": "Pessoa Chegando", "selected": True,  "color": "#34A97B"},
                {"name": "None",            "selected": False, "color": "#cccccc"}
            ]
        },
        # Percentis de CYCLE TIME (itens concluidos)
        "Aging.cycleTime.percentile50On": True,
        "Aging.cycleTime.percentile70On": True,
        "Aging.cycleTime.percentile85On": True,
        "Aging.cycleTime.percentile95On": True,
        # Alerta de itens parados (stalled) apos 7 dias sem movimentacao
        "Aging.stallAfterAge": 7,
        "Aging.stallAlertOn": True,
        "Aging.hCrosshairOn": True,
        # Features habilitadas no painel lateral
        "Aging.Percentuais Conclu\u00eddos": True,
        "Aging.Percentis de Ritmo": True,
        "Aging.Stalled Alert": True,
        "Aging.Aging Replay": False,
        "Aging.Cycle Time Filter": False,
        "Aging.Cursor": True,
        "Aging.Time Units": False,
        # Exibe itens concluidos junto com os em progresso
        "Aging.Sele\u00e7\u00e3o de itens conclu\u00eddos": True,
        "Aging.WIP Columns": True,
        "Aging/attrFilter/Tipo de Capta\u00e7\u00e3o de Profissional": [],
        "Aging/attrFilter/Data de In\u00edcio (Onboarding previsto)": []
    }
}

PAYLOAD = {
    "name": "Tempo de Vida - Pessoa Chegando",
    "type": 1,
    "configuration": json.dumps(WIDGET_CONFIG, ensure_ascii=False),
    "position": 5
}


def main():
    print("=" * 60)
    print("CRIANDO WIDGET: Tempo de Vida - Pessoa Chegando")
    print(f"Dashboard ID : {DASH_ID}")
    print(f"Workflow ID  : 4779  |  Board ID: 1620  |  Type ID: 430")
    print("=" * 60)

    url = f"{BASE_URL}/dashboardPages/{DASH_ID}/widgets"
    print(f"\nPOST {url}")

    resp = requests.post(url, headers=HEADERS, json=PAYLOAD)
    print(f"HTTP Status  : {resp.status_code}")

    try:
        body = resp.json()
        print(f"Response     : {json.dumps(body, indent=2, ensure_ascii=False)[:800]}")
        widget_id = body.get('data', {}).get('widget_id')
        if widget_id:
            print(f"\n[OK] Widget criado com sucesso! widget_id = {widget_id}")
            print(f"     URL: https://aircompany.businessmap.io/dashboard/{DASH_ID}")
        else:
            print(f"\n[WARN] Resposta sem widget_id. Verifique o body acima.")
    except Exception as e:
        print(f"[ERROR] Falha ao parsear resposta: {e}")
        print(resp.text[:500])


if __name__ == '__main__':
    main()