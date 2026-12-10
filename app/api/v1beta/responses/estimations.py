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
                                "min": 1.740232832301384e-05,
                                "max": 2.1502108309942407e-05,
                            },
                            "unit": "kWh",
                        },
                        "gwp": {
                            "type": "GWP",
                            "name": "Global Warming Potential",
                            "value": {
                                "min": 8.219453672154013e-06,
                                "max": 1.0098341842363505e-05,
                            },
                            "unit": "kgCO2eq",
                        },
                        "adpe": {
                            "type": "ADPe",
                            "name": "Abiotic Depletion Potential (elements)",
                            "value": {
                                "min": 1.3909605202075934e-11,
                                "max": 1.39649112340996e-11,
                            },
                            "unit": "kgSbeq",
                        },
                        "pe": {
                            "type": "PE",
                            "name": "Primary Energy",
                            "value": {
                                "min": 4.8111038728137295e-05,
                                "max": 5.871757953232019e-05,
                            },
                            "unit": "MJ",
                        },
                        "wcf": {
                            "type": "WCF",
                            "name": "Water Consumption Footprint",
                            "value": {
                                "min": 7.625990309950049e-05,
                                "max": 9.422582229888595e-05,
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
                                    "min": 1.740232832301384e-05,
                                    "max": 2.1502108309942407e-05,
                                },
                                "unit": "kWh",
                            },
                            "gwp": {
                                "type": "GWP",
                                "name": "Global Warming Potential",
                                "value": {
                                    "min": 7.975313047154013e-06,
                                    "max": 9.854201217363505e-06,
                                },
                                "unit": "kgCO2eq",
                            },
                            "adpe": {
                                "type": "ADPe",
                                "name": "Abiotic Depletion Potential (elements)",
                                "value": {
                                    "min": 2.3475740907745673e-13,
                                    "max": 2.9006344110112307e-13,
                                },
                                "unit": "kgSbeq",
                            },
                            "pe": {
                                "type": "PE",
                                "name": "Primary Energy",
                                "value": {
                                    "min": 4.5021563604469106e-05,
                                    "max": 5.5628104408652e-05,
                                },
                                "unit": "MJ",
                            },
                            "wcf": {
                                "type": "WCF",
                                "name": "Water Consumption Footprint",
                                "value": {
                                    "min": 7.625990309950049e-05,
                                    "max": 9.422582229888595e-05,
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
                                    "min": 2.44140625e-07,
                                    "max": 2.44140625e-07,
                                },
                                "unit": "kgCO2eq",
                            },
                            "adpe": {
                                "type": "ADPe",
                                "name": "Abiotic Depletion Potential (elements)",
                                "value": {
                                    "min": 1.3674847792998478e-11,
                                    "max": 1.3674847792998478e-11,
                                },
                                "unit": "kgSbeq",
                            },
                            "pe": {
                                "type": "PE",
                                "name": "Primary Energy",
                                "value": {
                                    "min": 3.0894751236681886e-06,
                                    "max": 3.0894751236681886e-06,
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
}
