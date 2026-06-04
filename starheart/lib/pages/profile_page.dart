// D:\starheart_code\starheart\lib\pages\profile_page.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state.dart';
import 'letter_page.dart';

class ProfilePage extends StatelessWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context) {
    final appState = Provider.of<AppState>(context);

    return Scaffold(
      backgroundColor: const Color(0xFFFAFAFA),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: const Text(
          '我的',
          style: TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w500,
            color: Color(0xFF4A4A4A),
            letterSpacing: 0.5,
          ),
        ),
        iconTheme: const IconThemeData(color: Color(0xFF6B6B6B), size: 20),
      ),
      body: Stack(
        children: [
          Padding(
            padding: const EdgeInsets.all(14.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('设置', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
                const SizedBox(height: 12),
                _buildSettingTile(
                  context,
                  appState,
                  '天气 IP',
                  appState.isAutoLocation ? '自动定位' : appState.city,
                ),
                _buildSettingTile(
                  context,
                  appState,
                  'API 模型',
                  appState.aiModel,
                ),
                _buildSettingTile(
                  context,
                  appState,
                  '关于 APP',
                  '',
                ),
              ],
            ),
          ),
          // 草图 4：右下角极简的邮件图标，用于唤起隐藏长信件
          Positioned(
            right: 16,
            bottom: 16,
            child: GestureDetector(
              onTap: () {
                Navigator.push(context, MaterialPageRoute(builder: (context) => const LetterPage()));
              },
              child: Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: Colors.white,
                  border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.black.withOpacity(0.04),
                      blurRadius: 8,
                      offset: const Offset(0, 2),
                    ),
                  ],
                ),
                child: const Icon(Icons.mail_outline_rounded, color: Color(0xFFB0B0B0), size: 20),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSettingTile(BuildContext context, AppState appState, String title, String value) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
      ),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 0),
        title: Text(title, style: const TextStyle(fontSize: 13, color: Color(0xFF4A4A4A))),
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (value.isNotEmpty) Text(value, style: const TextStyle(color: Color(0xFFB0B0B0), fontSize: 12)),
            const Icon(Icons.chevron_right_rounded, color: Color(0xFFB0B0B0), size: 18),
          ],
        ),
        onTap: () {
          if (title == '天气 IP') {
            _showWeatherIPDialog(context, appState);
          } else if (title == 'API 模型') {
            _showAPIModelDialog(context, appState);
          } else if (title == '关于 APP') {
            showAboutDialog(context: context, applicationName: '恒星心灵', applicationVersion: '1.0.0');
          }
        },
      ),
    );
  }

  void _showWeatherIPDialog(BuildContext context, AppState appState) {
    final controller = TextEditingController(text: appState.city);
    showDialog(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setS) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          title: const Text('天气 IP', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SwitchListTile(
                title: const Text('自动定位', style: TextStyle(fontSize: 13, color: Color(0xFF6B6B6B))),
                value: appState.isAutoLocation,
                activeColor: const Color(0xFFE8B4BC),
                onChanged: (v) {
                  appState.setAutoLocation(v);
                  setS(() {});
                },
              ),
              if (!appState.isAutoLocation)
                TextField(
                  controller: controller,
                  decoration: const InputDecoration(
                    hintText: '输入城市名称',
                    hintStyle: TextStyle(color: Color(0xFFB0B0B0), fontSize: 13),
                  ),
                  style: const TextStyle(fontSize: 14, color: Color(0xFF4A4A4A)),
                ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () {
                if (!appState.isAutoLocation) appState.updateCity(controller.text);
                Navigator.pop(context);
              },
              child: const Text('确定', style: TextStyle(color: Color(0xFFE8B4BC))),
            ),
          ],
        ),
      ),
    );
  }

  void _showAPIModelDialog(BuildContext context, AppState appState) {
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
      ),
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              title: const Text('Claude', style: TextStyle(fontSize: 13, color: Color(0xFF4A4A4A))),
              trailing: appState.aiModel == 'Claude' ? const Icon(Icons.check_rounded, color: Color(0xFFE8B4BC)) : null,
              onTap: () {
                appState.updateAiModel('Claude');
                Navigator.pop(context);
              },
            ),
            ListTile(
              title: const Text('国产模型', style: TextStyle(fontSize: 13, color: Color(0xFF4A4A4A))),
              trailing: appState.aiModel == 'Domestic' ? const Icon(Icons.check_rounded, color: Color(0xFFE8B4BC)) : null,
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
