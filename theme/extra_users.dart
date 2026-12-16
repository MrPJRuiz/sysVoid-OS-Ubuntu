import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ubuntu_provision/ubuntu_provision.dart';
import 'package:ubuntu_wizard/ubuntu_wizard.dart';

class ExtraUsersPage extends ConsumerWidget with ProvisioningPage {
  const ExtraUsersPage({super.key});

  static final _names = TextEditingController();
  static final _enabled = ValueNotifier(false);
  static final _failure = ValueNotifier(false);

  @override
  Future<bool> load(BuildContext context, WidgetRef ref) async {
    _failure.value = false;
    return true;
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final owner = ref.watch(identityModelProvider).username.toLowerCase();
    final taken = <String>{owner};
    for (final db in ['/etc/passwd', '/etc/group']) {
      taken.addAll(File(db).readAsLinesSync().map((s) => s.split(':').first));
    }
    return AnimatedBuilder(
      animation: Listenable.merge([_names, _enabled, _failure]),
      builder: (context, _) {
        final names = _enabled.value
            ? _names.text.trim().toLowerCase().split(RegExp(r'[,\s]+'))
            : <String>[];
        final valid = names.length <= 12 && names.toSet().length == names.length &&
            names.every((n) => RegExp(r'^[a-z][a-z0-9_-]{0,31}$').hasMatch(n) &&
                !taken.contains(n));
        return HorizontalPage(
          windowTitle: 'Additional users',
          title: 'Who else will use this computer?',
          bottomBar: WizardBar(
            leading: const BackWizardButton(),
            trailing: [
              NextWizardButton(
                enabled: valid,
                onNext: () async {
                  try {
                    final dir = await Directory('/run/sysvoid-setup').createTemp('users-');
                    try {
                      final file = await File('${dir.path}/names').writeAsString(names.join('\n'));
                      await file.rename('/run/sysvoid-setup/users');
                    } finally {
                      await dir.delete(recursive: true);
                    }
                  } on FileSystemException {
                    _failure.value = true;
                    rethrow;
                  }
                },
              ),
            ],
          ),
          children: [
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Add standard users'),
              value: _enabled.value,
              onChanged: (v) => _enabled.value = v ?? false,
            ),
            if (_enabled.value) ...[
              TextField(
                controller: _names,
                decoration: InputDecoration(
                  labelText: 'Usernames, separated by commas',
                  hintText: 'tom, alex',
                  errorText: valid || _names.text.isEmpty ? null : 'Use unique, available usernames starting with a letter.',
                ),
              ),
              const SizedBox(height: 12),
              Text('Sign-in names: ${names.join(', ')}'),
              const SizedBox(height: 12),
              const Text('Each person sets a password and chooses apps at first sign-in. Anyone at this PC can claim an unused account. Have each person sign in promptly.'),
            ] else
              const Text('You can add people later in Settings → Users.'),
            if (_failure.value) const Text('Could not save your choices. Please try again.'),
          ],
        );
      },
    );
  }
}
