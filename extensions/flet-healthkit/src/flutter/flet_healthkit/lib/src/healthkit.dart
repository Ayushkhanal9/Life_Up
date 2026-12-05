import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:health/health.dart';

/// Dart side of the bridge. Python calls "request_access" and "read".
///
/// "read" answers with a JSON list. Each item is one sample:
///   {"type": "ACTIVE_ENERGY_BURNED", "start": <ms>, "end": <ms>,
///    "value": 12.3, "unit": "KILOCALORIE", "source": "Ayush's Apple Watch",
///    "uuid": "...", "workout": {...} (workouts only)}
/// Python (life_up/health/healthkit.py) turns that list into a HealthBatch.
class HealthKitService extends FletService {
  HealthKitService({required super.control});

  final Health _health = Health();
  bool _configured = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }

  Future<void> _configure() async {
    if (!_configured) {
      await _health.configure();
      _configured = true;
    }
  }

  List<HealthDataType> _types(dynamic args) => (args["types"] as List)
      .map((name) => HealthDataType.values.byName(name as String))
      .toList();

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("HealthKit.$name($args)");
    await _configure();
    switch (name) {
      case "request_access":
        final types = _types(args);
        return await _health.requestAuthorization(
          types,
          permissions: types.map((_) => HealthDataAccess.READ).toList(),
        );
      case "read":
        final points = await _health.getHealthDataFromTypes(
          types: _types(args),
          startTime: DateTime.fromMillisecondsSinceEpoch(args["start"] as int),
          endTime: DateTime.fromMillisecondsSinceEpoch(args["end"] as int),
        );
        return jsonEncode(points.map(_point).toList());
      default:
        throw Exception("Unknown HealthKit method: $name");
    }
  }

  Map<String, dynamic> _point(HealthDataPoint p) {
    final value = p.value;
    final item = <String, dynamic>{
      "type": p.type.name,
      "start": p.dateFrom.millisecondsSinceEpoch,
      "end": p.dateTo.millisecondsSinceEpoch,
      "unit": p.unit.name,
      "source": p.sourceName,
      "uuid": p.uuid,
    };
    if (value is NumericHealthValue) {
      item["value"] = value.numericValue.toDouble();
    } else if (value is WorkoutHealthValue) {
      item["workout"] = {
        "activity": value.workoutActivityType.name,
        "energy": value.totalEnergyBurned,
        "energy_unit": value.totalEnergyBurnedUnit?.name,
        "distance": value.totalDistance,
        "distance_unit": value.totalDistanceUnit?.name,
      };
    }
    return item;
  }
}
