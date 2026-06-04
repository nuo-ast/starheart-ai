// D:\starheart_code\starheart\lib\pages\settings_page.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state.dart';

class SettingsPage extends StatelessWidget {
  const SettingsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final appState = Provider.of<AppState>(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('设置'),
        elevation: 0,
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          children: [
            // 1. 天气 IP 设置
            _buildSettingItem(
              context,
              '天气 IP',
              appState.isAutoLocation ? '自动定位' : appState.city,
              onTap: () => _showWeatherIPDialog(context, appState),
            ),
            // 2. API 模型设置
            _buildSettingItem(
              context,
              'API 模型',
              appState.aiModel,
              onTap: () => _showAPIModelDialog(context, appState),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSettingItem(BuildContext context, String title, String value, {required VoidCallback onTap}) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(title, style: const TextStyle(fontSize: 16)),
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(value, style: const TextStyle(color: Colors.grey)),
          const Icon(Icons.chevron_right, color: Colors.grey),
        ],
      ),
      onTap: onTap,
    );
  }

  void _showWeatherIPDialog(BuildContext context, AppState appState) {
    final controller = TextEditingController(text: appState.city);
    showDialog(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setS) => AlertDialog(
          title: const Text('天气 IP'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SwitchListTile(
                title: const Text('自动定位'),
                value: appState.isAutoLocation,
                onChanged: (v) {
                  appState.setAutoLocation(v);
                  setS(() {});
                },
              ),
              if (!appState.isAutoLocation)
                TextField(
                  controller: controller,
                  decoration: const InputDecoration(hintText: '输入城市名称'),
                ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context), child: const Text('确定')),
          ],
        ),
      ),
    ).then((_) {
      if (!appState.isAutoLocation) appState.updateCity(controller.text);
    });
  }

  void _showAPIModelDialog(BuildContext context, AppState appState) {
    showModalBottomSheet(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              title: const Text('Claude'),
              trailing: appState.aiModel == 'Claude' ? const Icon(Icons.check) : null,
              onTap: () {
                appState.updateAiModel('Claude');
                Navigator.pop(context);
              },
            ),
            ListTile(
              title: const Text('国产模型'),
              trailing: appState.aiModel == 'Domestic' ? const Icon(Icons.check) : null,
              onTap: () {
                appState.updateAiModel('Domestic');
                Navigator.pop(context);
              },
            ),
          ],
        ),
      ),
    );
  }
}
