"""Vendor API payloads in the documented shapes (trimmed to the fields the connectors read)."""

from __future__ import annotations

from typing import Any

# -----------------------------------------------------------------------------
# Philips Hue CLIP v2: GET /clip/v2/resource
# -----------------------------------------------------------------------------
HUE_RESOURCES: list[dict[str, Any]] = [
    {
        "id": "dev-bridge",
        "type": "device",
        "metadata": {"name": "Hue Bridge"},
        "services": [{"rid": "bridge-1", "rtype": "bridge"}],
    },
    {"id": "bridge-1", "type": "bridge", "owner": {"rid": "dev-bridge", "rtype": "device"}},
    {
        "id": "dev-lamp",
        "type": "device",
        "metadata": {"name": "Sofa Lampe"},
        "product_data": {"product_name": "Hue color lamp", "product_archetype": "sultan_bulb"},
        "services": [{"rid": "light-lamp", "rtype": "light"}, {"rid": "zb-lamp", "rtype": "zigbee_connectivity"}],
    },
    {
        "id": "light-lamp",
        "type": "light",
        "owner": {"rid": "dev-lamp", "rtype": "device"},
        "on": {"on": True},
        "dimming": {"brightness": 63.4},
        "color_temperature": {
            "mirek": 370,
            "mirek_valid": True,
            "mirek_schema": {"mirek_minimum": 153, "mirek_maximum": 500},
        },
        "color": {"xy": {"x": 0.4573, "y": 0.41}},
    },
    {"id": "zb-lamp", "type": "zigbee_connectivity", "owner": {"rid": "dev-lamp"}, "status": "connected"},
    {
        "id": "dev-plug",
        "type": "device",
        "metadata": {"name": "Weihnachtsbaum"},
        "product_data": {"product_name": "Hue smart plug", "product_archetype": "plug"},
        "services": [{"rid": "light-plug", "rtype": "light"}, {"rid": "zb-plug", "rtype": "zigbee_connectivity"}],
    },
    {"id": "light-plug", "type": "light", "owner": {"rid": "dev-plug"}, "on": {"on": False}},
    {"id": "zb-plug", "type": "zigbee_connectivity", "owner": {"rid": "dev-plug"}, "status": "connectivity_issue"},
    {
        "id": "dev-motion",
        "type": "device",
        "metadata": {"name": "Flur Sensor"},
        "product_data": {"product_name": "Hue motion sensor"},
        "services": [
            {"rid": "motion-1", "rtype": "motion"},
            {"rid": "temp-1", "rtype": "temperature"},
            {"rid": "level-1", "rtype": "light_level"},
            {"rid": "power-1", "rtype": "device_power"},
        ],
    },
    {"id": "motion-1", "type": "motion", "motion": {"motion_report": {"motion": True}}},
    {"id": "temp-1", "type": "temperature", "temperature": {"temperature_report": {"temperature": 19.86}}},
    {"id": "level-1", "type": "light_level", "light_level": {"light_level_report": {"light_level": 20001}}},
    {"id": "power-1", "type": "device_power", "power_state": {"battery_level": 77}},
    {
        "id": "dev-button",
        "type": "device",
        "metadata": {"name": "Dimmschalter"},
        "services": [{"rid": "button-1", "rtype": "button"}],
    },
    {
        "id": "room-living",
        "type": "room",
        "metadata": {"name": "Wohnzimmer"},
        "children": [{"rid": "dev-lamp", "rtype": "device"}, {"rid": "dev-plug", "rtype": "device"}],
        "services": [{"rid": "group-living", "rtype": "grouped_light"}],
    },
    {
        "id": "zone-tv",
        "type": "zone",
        "metadata": {"name": "TV-Ecke"},
        "children": [{"rid": "light-lamp", "rtype": "light"}],
        "services": [{"rid": "group-tv", "rtype": "grouped_light"}],
    },
    {"id": "group-living", "type": "grouped_light", "on": {"on": True}},
    {
        "id": "scene-relax",
        "type": "scene",
        "metadata": {"name": "Entspannen"},
        "group": {"rid": "room-living", "rtype": "room"},
        "actions": [
            {"target": {"rid": "light-lamp"}, "action": {"color": {"xy": {"x": 0.5, "y": 0.4}}}},
            {"target": {"rid": "light-plug"}, "action": {"color_temperature": {"mirek": 370}}},
        ],
    },
]

# -----------------------------------------------------------------------------
# SmartThings: GET /v1/devices, /locations, /rooms, /scenes, /devices/{id}/status
# -----------------------------------------------------------------------------
ST_DEVICES = [
    {
        "deviceId": "11111111-1111-1111-1111-111111111111",
        "label": "Esstisch",
        "roomId": "room-dining",
        "components": [
            {
                "id": "main",
                "capabilities": [{"id": "switch"}, {"id": "switchLevel"}, {"id": "colorTemperature"}],
                "categories": [{"name": "Light"}],
            }
        ],
    },
    {
        "deviceId": "22222222-2222-2222-2222-222222222222",
        "label": "Heizung Bad",
        "roomId": "room-bath",
        "components": [
            {
                "id": "main",
                "capabilities": [
                    {"id": "temperatureMeasurement"},
                    {"id": "thermostatMode"},
                    {"id": "thermostatHeatingSetpoint"},
                    {"id": "thermostatOperatingState"},
                ],
                "categories": [{"name": "Thermostat"}],
            }
        ],
    },
    {
        "deviceId": "33333333-3333-3333-3333-333333333333",
        "label": "Haustür",
        "components": [{"id": "main", "capabilities": [{"id": "lock"}, {"id": "battery"}], "categories": []}],
    },
]
ST_STATUS = {
    "11111111-1111-1111-1111-111111111111": {
        "components": {
            "main": {
                "switch": {"switch": {"value": "on"}},
                "switchLevel": {"level": {"value": 80}},
                "colorTemperature": {"colorTemperature": {"value": 3000}},
            }
        }
    },
    "22222222-2222-2222-2222-222222222222": {
        "components": {
            "main": {
                "temperatureMeasurement": {"temperature": {"value": 68, "unit": "F"}},
                "thermostatMode": {
                    "thermostatMode": {"value": "heat"},
                    "supportedThermostatModes": {"value": ["off", "heat", "auto"]},
                },
                "thermostatHeatingSetpoint": {"heatingSetpoint": {"value": 70, "unit": "F"}},
                "thermostatOperatingState": {"thermostatOperatingState": {"value": "heating"}},
            }
        }
    },
    "33333333-3333-3333-3333-333333333333": {
        "components": {"main": {"lock": {"lock": {"value": "locked"}}, "battery": {"battery": {"value": 44}}}}
    },
}

# -----------------------------------------------------------------------------
# Google SDM: GET /v1/enterprises/{project}/devices
# -----------------------------------------------------------------------------
PROJECT = "2f6989ca-c756-4625-8cdc-d5b1edfb2dcd"
T = "sdm.devices.traits."
GOOGLE_DEVICES = {
    "devices": [
        {
            "name": f"enterprises/{PROJECT}/devices/AVPHwEu1",
            "type": "sdm.devices.types.THERMOSTAT",
            "traits": {
                f"{T}Info": {"customName": ""},
                f"{T}Connectivity": {"status": "ONLINE"},
                f"{T}Humidity": {"ambientHumidityPercent": 41},
                f"{T}Temperature": {"ambientTemperatureCelsius": 20.73},
                f"{T}ThermostatMode": {"mode": "HEATCOOL", "availableModes": ["HEAT", "COOL", "HEATCOOL", "OFF"]},
                f"{T}ThermostatEco": {"mode": "OFF", "heatCelsius": 15.0, "coolCelsius": 28.0},
                f"{T}ThermostatHvac": {"status": "HEATING"},
                f"{T}ThermostatTemperatureSetpoint": {"heatCelsius": 20.5, "coolCelsius": 24.5},
            },
            "parentRelations": [
                {"parent": f"enterprises/{PROJECT}/structures/S1/rooms/R1", "displayName": "Wohnzimmer"}
            ],
        },
        {
            "name": f"enterprises/{PROJECT}/devices/AVPHwEu2",
            "type": "sdm.devices.types.DOORBELL",
            "traits": {f"{T}Info": {"customName": "Klingel"}, f"{T}Connectivity": {"status": "OFFLINE"}},
            "parentRelations": [{"parent": f"enterprises/{PROJECT}/structures/S1/rooms/R2", "displayName": "Eingang"}],
        },
    ]
}
