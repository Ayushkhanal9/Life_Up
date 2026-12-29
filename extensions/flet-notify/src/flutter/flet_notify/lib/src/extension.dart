import 'package:flet/flet.dart';

import 'notifier.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "Notifier":
        return NotifierService(control: control);
      default:
        return null;
    }
  }
}
