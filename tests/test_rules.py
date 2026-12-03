"""Unit tests for the safety rule engine."""

import time
import sys
from pathlib import Path
from unittest.mock import MagicMock

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from safety.rule_engine import SafetyRuleEngine
from safety.severity import escalate, from_events, SAFE, WARNING, CRITICAL
from vision.detector import Detection


def _person(track_id=1, conf=0.9, bbox=None):
    return Detection(
        class_id=0,
        class_name="person",
        confidence=conf,
        bbox=bbox or [100, 100, 200, 200],
        tracker_id=track_id,
    )


def test_point_in_polygon_inside():
    engine = SafetyRuleEngine()
    poly = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]
    assert engine._point_in_polygon(0.5, 0.5, poly) is True


def test_point_in_polygon_outside():
    engine = SafetyRuleEngine()
    poly = [[0.0, 0.0], [0.3, 0.0], [0.3, 0.3], [0.0, 0.3]]
    assert engine._point_in_polygon(0.9, 0.9, poly) is False


def test_crowding_triggers_when_over_threshold():
    engine = SafetyRuleEngine()
    engine.rules["crowding"]["max_persons"] = 2
    engine.rules["crowding"]["cooldown"] = 0
    engine._event_cooldowns.clear()

    detections = [_person(i) for i in range(4)]
    tracker = MagicMock()
    tracker.get_inactive_tracks.return_value = []

    status, events = engine.evaluate(detections, tracker, zones=[])
    crowding = [e for e in events if e.event_type == "crowding"]
    assert len(crowding) == 1
    assert status == WARNING


def test_no_crowding_under_threshold():
    engine = SafetyRuleEngine()
    engine.rules["crowding"]["max_persons"] = 5
    detections = [_person(1), _person(2)]
    tracker = MagicMock()
    tracker.get_inactive_tracks.return_value = []

    status, events = engine.evaluate(detections, tracker, zones=[])
    assert not any(e.event_type == "crowding" for e in events)
    assert status == SAFE


def test_zone_violation_after_min_duration():
    engine = SafetyRuleEngine()
    engine.rules["restricted_zone"]["min_duration"] = 0.0
    engine.rules["restricted_zone"]["cooldown"] = 0
    engine._event_cooldowns.clear()

    # Person center at ~150,150 on 640x480 -> relative ~0.23, 0.31
    # Zone covers left-bottom area in default, use a zone covering center
    zones = [{
        "name": "Test Zone",
        "points": [[0.0, 0.0], [0.5, 0.0], [0.5, 0.5], [0.0, 0.5]],
        "severity": "critical",
        "frame_width": 640,
        "frame_height": 480,
    }]

    det = _person(track_id=7, bbox=[100, 100, 200, 200])
    tracker = MagicMock()
    tracker.get_inactive_tracks.return_value = []

    # First call seeds the violation timer
    engine._zone_violations["7:Test Zone"] = time.time() - 5.0
    status, events = engine.evaluate([det], tracker, zones=zones)

    zone_events = [e for e in events if e.event_type == "restricted_zone"]
    assert len(zone_events) == 1
    assert zone_events[0].severity == "critical"
    assert status == CRITICAL


def test_severity_helpers():
    assert escalate(SAFE, WARNING) == WARNING
    assert escalate(WARNING, CRITICAL) == CRITICAL
    assert escalate(CRITICAL, WARNING) == CRITICAL
    assert from_events([]) == SAFE
    assert from_events([WARNING, CRITICAL]) == CRITICAL


def test_disabled_ppe_rule_does_not_fire():
    engine = SafetyRuleEngine()
    # PPE rule is now enabled since custom YOLO model trained
    assert engine.rules["ppe_missing"]["enabled"] is True
    assert engine.rules["fall_detected"]["enabled"] is False
    assert engine.rules["fire_smoke"]["enabled"] is False
