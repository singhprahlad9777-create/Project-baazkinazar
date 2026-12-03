"""
Baaz Ki Nazar — Safety Rule Engine

Evaluates detections and tracking data against configurable safety rules
to generate safety events. Each rule is a separate, testable unit.
"""

import logging
import time
import json
from typing import Optional
from dataclasses import dataclass, field

from vision.detector import Detection
from vision.tracker import ObjectTracker, TrackedObject

logger = logging.getLogger(__name__)


@dataclass
class SafetyEvaluation:
    """Result of evaluating a safety rule."""
    triggered: bool = False
    event_type: str = ""
    severity: str = "warning"
    confidence: float = 0.0
    description: str = ""
    rule_id: str = ""
    track_id: Optional[int] = None
    evidence_needed: bool = False
    recommended_action: str = ""


class SafetyRuleEngine:
    """Configurable safety rule engine.
    
    Evaluates detections and tracking state against defined rules.
    Maintains temporal state for duration-based rules.
    """

    def __init__(self):
        self.rules: dict[str, dict] = {}
        self._zone_violations: dict[str, float] = {}  # track_id:zone -> first_seen
        self._inactivity_alerts: dict[int, float] = {}  # track_id -> alert_time
        self._event_cooldowns: dict[str, float] = {}  # event_key -> last_triggered
        self._setup_default_rules()

    def _setup_default_rules(self):
        """Configure default safety rules."""
        self.rules = {
            "restricted_zone": {
                "id": "rule_zone",
                "name": "Restricted Zone Entry",
                "event_type": "restricted_zone",
                "enabled": True,
                "severity": "critical",
                "min_confidence": 0.45,
                "min_duration": 0.5,
                "cooldown": 15.0,
                "description": "Person detected in restricted zone",
            },
            "inactivity": {
                "id": "rule_inactivity",
                "name": "Worker Inactivity",
                "event_type": "inactivity",
                "enabled": True,
                "severity": "warning",
                "min_confidence": 0.4,
                "min_duration": 60.0,
                "cooldown": 120.0,
                "description": "Worker stationary for extended period — may require attention",
            },
            "crowding": {
                "id": "rule_crowding",
                "name": "Area Crowding",
                "event_type": "crowding",
                "enabled": True,
                "severity": "warning",
                "min_confidence": 0.5,
                "min_duration": 5.0,
                "cooldown": 60.0,
                "max_persons": 5,
                "description": "Unusual number of persons detected in view",
            },
            "fall_detected": {
                "id": "rule_fall",
                "name": "Possible Fall Detection",
                "event_type": "fall_detected",
                "enabled": False,  # Requires trained model
                "severity": "critical",
                "min_confidence": 0.6,
                "min_duration": 3.0,
                "cooldown": 60.0,
                "description": "Possible worker fall detected — requires immediate verification",
            },
            "ppe_missing": {
                "id": "rule_ppe",
                "name": "PPE Violation",
                "event_type": "ppe_missing",
                "enabled": True,  # Now enabled with trained PPE model
                "severity": "critical",
                "min_confidence": 0.4,
                "min_duration": 3.0,
                "cooldown": 60.0,
                "description": "Required PPE not detected on worker — visual confirmation needed",
            },
            "fire_smoke": {
                "id": "rule_fire",
                "name": "Fire/Smoke Detection",
                "event_type": "fire_smoke",
                "enabled": False,  # Requires trained fire model
                "severity": "critical",
                "min_confidence": 0.6,
                "min_duration": 2.0,
                "cooldown": 30.0,
                "description": "Possible fire or smoke detected — requires immediate verification",
            },
        }

    def evaluate(
        self,
        detections: list[Detection],
        tracker: ObjectTracker,
        zones: list[dict] = None,
        ppe_detections: list[Detection] = None,
    ) -> tuple[str, list[SafetyEvaluation]]:
        """Evaluate all enabled rules against current detections.
        
        Args:
            detections: Current frame person detections
            tracker: Object tracker with temporal state
            zones: List of restricted zone definitions
            ppe_detections: Current frame PPE detections
            
        Returns:
            Tuple of (overall_safety_status, list of triggered evaluations)
        """
        triggered_events: list[SafetyEvaluation] = []
        current_time = time.time()
        
        # Person detections only
        person_detections = [d for d in detections if d.class_name == "person"]

        # Rule 1: Restricted Zone Entry
        if self.rules["restricted_zone"]["enabled"] and zones:
            zone_events = self._evaluate_zone_rule(
                person_detections, tracker, zones, current_time
            )
            triggered_events.extend(zone_events)

        # Rule 2: Worker Inactivity
        if self.rules["inactivity"]["enabled"]:
            inactivity_events = self._evaluate_inactivity_rule(
                tracker, current_time
            )
            triggered_events.extend(inactivity_events)

        # Rule 3: Crowding
        if self.rules["crowding"]["enabled"]:
            crowding_event = self._evaluate_crowding_rule(
                person_detections, current_time
            )
            if crowding_event:
                triggered_events.append(crowding_event)
        
        # Rule 4: PPE Violation
        logger.info(f"Evaluating PPE detections: {len(ppe_detections) if ppe_detections else 0}")
        if self.rules["ppe_missing"]["enabled"] and ppe_detections:
            ppe_events = self._evaluate_ppe_rule(
                person_detections, ppe_detections, current_time
            )
            triggered_events.extend(ppe_events)
            logger.info(f"PPE evaluation triggered {len(ppe_events)} events")

        # Determine overall status
        overall_status = self._determine_overall_status(triggered_events)

        return overall_status, triggered_events

    def _evaluate_ppe_rule(
        self,
        person_detections: list[Detection],
        ppe_detections: list[Detection],
        current_time: float,
    ) -> list[SafetyEvaluation]:
        """Check for missing PPE equipment on detected workers."""
        events = []
        rule = self.rules["ppe_missing"]
        
        # Check each person
        for person in person_detections:
            has_vest = any(d.class_name == "vest" for d in ppe_detections)
            has_helmet = any(d.class_name == "helmet" for d in ppe_detections)
            has_gloves = any(d.class_name == "gloves" for d in ppe_detections)
            
            missing = []
            if not has_vest: missing.append("Vest")
            if not has_helmet: missing.append("Helmet")
            if not has_gloves: missing.append("Gloves")
            
            if missing:
                description = f"Missing PPE: {', '.join(missing)}"
                events.append(self._create_ppe_event(rule, description, person.tracker_id, 0.4))
        return events

    def _create_ppe_event(self, rule, description, track_id, confidence) -> SafetyEvaluation:
        return SafetyEvaluation(
            triggered=True,
            event_type="ppe_missing",
            severity=rule["severity"],
            confidence=confidence,
            description=description,
            rule_id=rule["id"],
            track_id=track_id,
            evidence_needed=True,
            recommended_action="Verify if worker is equipped with required PPE.",
        )

    def _evaluate_zone_rule(
        self,
        detections: list[Detection],
        tracker: ObjectTracker,
        zones: list[dict],
        current_time: float,
    ) -> list[SafetyEvaluation]:
        """Check if any detected person is inside a restricted hazard zone."""
        events = []
        rule = self.rules["restricted_zone"]

        for idx, det in enumerate(detections):
            track_id = det.tracker_id if det.tracker_id is not None else (idx + 1)
            x1, y1, x2, y2 = det.bbox
            
            # Key worker touchpoints: center, feet (bottom-center), bottom-left, bottom-right
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            check_points = [
                (cx, cy),          # Torso / Center
                (cx, y2),          # Feet / Floor contact
                (x1 + (x2-x1)*0.25, y2), # Left step
                (x1 + (x2-x1)*0.75, y2), # Right step
            ]

            for zone in zones:
                zone_name = zone.get("name", "Unknown")
                points = zone.get("points", [])
                if not points:
                    continue

                frame_w = zone.get("frame_width", 640)
                frame_h = zone.get("frame_height", 480)

                # Check if any worker touchpoint enters the hazard polygon
                is_inside = any(
                    self._point_in_polygon(px / frame_w, py / frame_h, points)
                    for px, py in check_points
                )

                violation_key = f"{track_id}:{zone_name}"

                if is_inside:
                    if violation_key not in self._zone_violations:
                        self._zone_violations[violation_key] = current_time

                    duration = current_time - self._zone_violations[violation_key]

                    if duration >= rule["min_duration"]:
                        if not self._check_cooldown(
                            f"zone_{violation_key}", rule["cooldown"], current_time
                        ):
                            continue

                        events.append(SafetyEvaluation(
                            triggered=True,
                            event_type="restricted_zone",
                            severity=zone.get("severity", rule["severity"]),
                            confidence=det.confidence,
                            description=(
                                f"Worker (ID: {track_id}) breached restricted hazard "
                                f"zone '{zone_name}' for {duration:.1f}s."
                            ),
                            rule_id=rule["id"],
                            track_id=track_id,
                            evidence_needed=True,
                            recommended_action=(
                                f"Verify authorization for worker in zone '{zone_name}'. "
                                f"Initiate perimeter clearance protocol if unauthorized."
                            ),
                        ))
                else:
                    # Clear active breach timer when worker steps out
                    self._zone_violations.pop(violation_key, None)

        return events

    def _evaluate_inactivity_rule(
        self,
        tracker: ObjectTracker,
        current_time: float,
    ) -> list[SafetyEvaluation]:
        """Check for workers who have been stationary too long."""
        events = []
        rule = self.rules["inactivity"]

        inactive_tracks = tracker.get_inactive_tracks(
            min_inactive_seconds=rule["min_duration"]
        )

        for track in inactive_tracks:
            if not self._check_cooldown(
                f"inactivity_{track.track_id}",
                rule["cooldown"],
                current_time,
            ):
                continue

            inactive_duration = current_time - track.last_movement_time
            events.append(SafetyEvaluation(
                triggered=True,
                event_type="inactivity",
                severity=rule["severity"],
                confidence=track.confidence,
                description=(
                    f"Person (Track ID: {track.track_id}) stationary for "
                    f"{inactive_duration:.0f}s. This may indicate a fall, "
                    f"injury, or fatigue. Requires human verification."
                ),
                rule_id=rule["id"],
                track_id=track.track_id,
                evidence_needed=True,
                recommended_action=(
                    "Check on the stationary worker. "
                    "May indicate a health concern or equipment issue."
                ),
            ))

        return events

    def _evaluate_crowding_rule(
        self,
        detections: list[Detection],
        current_time: float,
    ) -> Optional[SafetyEvaluation]:
        """Check if too many persons are detected in the frame."""
        rule = self.rules["crowding"]
        max_persons = rule.get("max_persons", 5)

        if len(detections) > max_persons:
            if not self._check_cooldown("crowding", rule["cooldown"], current_time):
                return None

            avg_conf = (
                sum(d.confidence for d in detections) / len(detections)
                if detections else 0
            )

            return SafetyEvaluation(
                triggered=True,
                event_type="crowding",
                severity=rule["severity"],
                confidence=avg_conf,
                description=(
                    f"{len(detections)} persons detected in view "
                    f"(threshold: {max_persons}). This may indicate "
                    f"an unsafe crowding situation."
                ),
                rule_id=rule["id"],
                evidence_needed=True,
                recommended_action=(
                    "Review camera feed for unsafe crowding. "
                    "Consider if the area capacity is being exceeded."
                ),
            )

        return None

    def _check_cooldown(
        self, event_key: str, cooldown: float, current_time: float
    ) -> bool:
        """Check if an event is within its cooldown period.
        
        Returns True if the event should be triggered (not in cooldown).
        """
        last_triggered = self._event_cooldowns.get(event_key, 0)
        if current_time - last_triggered < cooldown:
            return False
        self._event_cooldowns[event_key] = current_time
        return True

    def _determine_overall_status(
        self, events: list[SafetyEvaluation]
    ) -> str:
        """Determine overall safety status from triggered events."""
        if not events:
            return "safe"

        severities = [e.severity for e in events if e.triggered]
        if "critical" in severities:
            return "critical"
        elif "warning" in severities:
            return "warning"
        return "safe"

    @staticmethod
    def _point_in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
        """Ray-casting algorithm for point-in-polygon test."""
        n = len(polygon)
        inside = False
        j = n - 1

        for i in range(n):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                inside = not inside
            j = i

        return inside

    def get_enabled_rules(self) -> list[dict]:
        """Return list of enabled rules."""
        return [r for r in self.rules.values() if r["enabled"]]

    def get_all_rules(self) -> list[dict]:
        """Return all rules with their enabled/disabled status."""
        return list(self.rules.values())

    def enable_rule(self, rule_key: str, enabled: bool = True):
        """Enable or disable a rule."""
        if rule_key in self.rules:
            self.rules[rule_key]["enabled"] = enabled
            logger.info(f"Rule '{rule_key}' {'enabled' if enabled else 'disabled'}")

    def update_rule_config(self, rule_key: str, config: dict):
        """Update rule configuration parameters."""
        if rule_key in self.rules:
            self.rules[rule_key].update(config)
            logger.info(f"Rule '{rule_key}' updated: {config}")
