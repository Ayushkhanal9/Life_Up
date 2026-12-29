import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

/// Dart side of the notification bridge. Python calls:
///   request_permission, show {id,title,body}, schedule {id,title,body,at(ms)},
///   cancel {id}, cancel_all
class NotifierService extends FletService {
  NotifierService({required super.control});

  static final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  static bool _ready = false;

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

  Future<void> _setup() async {
    if (_ready) return;
    tzdata.initializeTimeZones();
    // Don't ask for permission at launch; Python asks when Focus first starts.
    const darwin = DarwinInitializationSettings(
      requestAlertPermission: false,
      requestSoundPermission: false,
      requestBadgePermission: false,
    );
    await _plugin.initialize(
      settings: const InitializationSettings(iOS: darwin, macOS: darwin),
    );
    _ready = true;
  }

  NotificationDetails _details({required bool sound}) {
    final darwin = DarwinNotificationDetails(
      presentAlert: true,
      presentBanner: true,
      presentList: true,
      presentSound: sound,
      threadIdentifier: "focus", // groups Focus banners together
    );
    return NotificationDetails(iOS: darwin, macOS: darwin);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("Notifier.$name($args)");
    await _setup();
    switch (name) {
      case "request_permission":
        final ios = _plugin.resolvePlatformSpecificImplementation<
            IOSFlutterLocalNotificationsPlugin>();
        final mac = _plugin.resolvePlatformSpecificImplementation<
            MacOSFlutterLocalNotificationsPlugin>();
        final granted = await (ios?.requestPermissions(alert: true, sound: true) ??
            mac?.requestPermissions(alert: true, sound: true));
        return granted ?? false;
      case "show":
        await _plugin.show(
          id: args["id"] as int,
          title: args["title"] as String?,
          body: args["body"] as String?,
          notificationDetails: _details(sound: false),
        );
        return true;
      case "schedule":
        await _plugin.zonedSchedule(
          id: args["id"] as int,
          title: args["title"] as String?,
          body: args["body"] as String?,
          scheduledDate: tz.TZDateTime.fromMillisecondsSinceEpoch(tz.UTC, args["at"] as int),
          notificationDetails: _details(sound: true),
          androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        );
        return true;
      case "cancel":
        await _plugin.cancel(id: args["id"] as int);
        return true;
      case "cancel_all":
        await _plugin.cancelAll();
        return true;
      default:
        throw Exception("Unknown Notifier method: $name");
    }
  }
}
