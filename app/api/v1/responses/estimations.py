ESTIMATIONS_RESPONSES = {
    200: {
        "description": "Environmental impact estimation with min/max intervals.",
        "content": {
            "application/json": {
                "example": {
                    "impacts": {
                        "energy": {
                            "type": "energy",
                            "name": "Energy",
                            "value": {
                                "min": 4.134116251305614e-05,
                                "max": 4.429300410364471e-05,
                            },
                            "unit": "kWh",
                        },
                        "gwp": {
                            "type": "GWP",
                            "name": "Global Warming Potential",
                            "value": {
                                "min": 1.8100326924505963e-05,
                                "max": 1.9235014831928208e-05,
                            },
                            "unit": "kgCO2eq",
                        },
                        "adpe": {
                            "type": "ADPe",
                            "name": "Abiotic Depletion Potential (elements)",
                            "value": {
                                "min": 1.277929740087792e-10,
                                "max": 1.280838779975317e-10,
                            },
                            "unit": "kgSbeq",
                        },
                        "pe": {
                            "type": "PE",
                            "name": "Primary Energy",
                            "value": {
                                "min": 0.00042848075485649525,
                                "max": 0.0004570793769227535,
                            },
                            "unit": "MJ",
                        },
                        "wcf": {
                            "type": "WCF",
                            "name": "Water Consumption Footprint",
                            "value": {
                                "min": 0.00014908725633208393,
                                "max": 0.0001597323842655038,
                            },
                            "unit": "L",
                        },
                        "usage": {
                            "type": "usage",
                            "name": "Usage",
                            "energy": {
                                "type": "energy",
                                "name": "Energy",
                                "value": {
                                    "min": 4.134116251305614e-05,
                                    "max": 4.429300410364471e-05,
                                },
                                "unit": "kWh",
                            },
                            "gwp": {
                                "type": "GWP",
                                "name": "Global Warming Potential",
                                "value": {
                                    "min": 1.5891542870018782e-05,
                                    "max": 1.7026230777441027e-05,
                                },
                                "unit": "kgCO2eq",
                            },
                            "adpe": {
                                "type": "ADPe",
                                "name": "Abiotic Depletion Potential (elements)",
                                "value": {
                                    "min": 4.074171565661683e-12,
                                    "max": 4.365075554414186e-12,
                                },
                                "unit": "kgSbeq",
                            },
                            "pe": {
                                "type": "PE",
                                "name": "Primary Energy",
                                "value": {
                                    "min": 0.0004005297188914931,
                                    "max": 0.0004291283409577514,
                                },
                                "unit": "MJ",
                            },
                            "wcf": {
                                "type": "WCF",
                                "name": "Water Consumption Footprint",
                                "value": {
                                    "min": 0.00014908725633208393,
                                    "max": 0.0001597323842655038,
                                },
                                "unit": "L",
                            },
                        },
                        "embodied": {
                            "type": "embodied",
                            "name": "Embodied",
                            "gwp": {
                                "type": "GWP",
                                "name": "Global Warming Potential",
                                "value": {
                                    "min": 2.2087840544871798e-06,
                                    "max": 2.2087840544871798e-06,
                                },
                                "unit": "kgCO2eq",
                            },
                            "adpe": {
                                "type": "ADPe",
                                "name": "Abiotic Depletion Potential (elements)",
                                "value": {
                                    "min": 1.2371880244311753e-10,
                                    "max": 1.2371880244311753e-10,
                                },
                                "unit": "kgSbeq",
                            },
                            "pe": {
                                "type": "PE",
                                "name": "Primary Energy",
                                "value": {
                                    "min": 2.7951035965002146e-05,
                                    "max": 2.7951035965002146e-05,
                                },
                                "unit": "MJ",
                            },
                        },
                        "warnings": [
                            {
                                "code": "model-arch-not-released",
                                "message": "The model architecture has not been released, expect lower precision.",
                            },
                            {
                                "code": "model-arch-multimodal",
                                "message": "The model architecture is multimodal, expect lower precision.",
                            },
                        ],
                        "errors": None,
                    }
                }
            }
        },
    },
    404: {
        "description": "Unknown model, provider or electricity mix zone: no estimate is computed.",
        "content": {
            "application/json": {
                "example": {
                    "detail": [
                        {
                            "code": "model-not-registered",
                            "message": "No default deployment for `openai/does-not-exist`. Supply a namespaced model ID and its provider.",
                        }
                    ]
                }
            }
        },
    },
}
