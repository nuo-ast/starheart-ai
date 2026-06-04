// D:\starheart_code\starheart\lib\providers\app_state.dart
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

class AppState extends ChangeNotifier {
  String _luchenRemark = '路辰';
  String _chatBackgroundImage = '';
  String _userNickname = '小诺';
  
  // 头像
  String _luchenAvatar = ''; // 路径或 URL
  String _userAvatar = '';
  
  // 天气与位置
  String _city = '北京';
  bool _isAutoLocation = true;
  
  // 提醒系统
  bool _remindersEnabled = true;
  
  // AI模型
  String _aiModel = 'Claude';

  String get luchenRemark => _luchenRemark;
  String get chatBackgroundImage => _chatBackgroundImage;
  String get userNickname => _userNickname;
  String get luchenAvatar => _luchenAvatar;
  String get userAvatar => _userAvatar;
  String get city => _city;
  bool get isAutoLocation => _isAutoLocation;
  bool get remindersEnabled => _remindersEnabled;
  String get aiModel => _aiModel;

  AppState() {
    _loadFromPrefs();
  }

  Future<void> _loadFromPrefs() async {
    final prefs = await SharedPreferences.getInstance();
    _luchenRemark = prefs.getString('luchenRemark') ?? '路辰';
    _chatBackgroundImage = prefs.getString('chatBackgroundImage') ?? '';
    _userNickname = prefs.getString('userNickname') ?? '小诺';
    _luchenAvatar = prefs.getString('luchenAvatar') ?? '';
    _userAvatar = prefs.getString('userAvatar') ?? '';
    _city = prefs.getString('city') ?? '北京';
    _isAutoLocation = prefs.getBool('isAutoLocation') ?? true;
    _remindersEnabled = prefs.getBool('remindersEnabled') ?? true;
    _aiModel = prefs.getString('aiModel') ?? 'Claude';
    notifyListeners();
  }

  Future<void> updateLuchenRemark(String name) async {
    _luchenRemark = name;
    (await SharedPreferences.getInstance()).setString('luchenRemark', name);
    notifyListeners();
  }

  Future<void> updateLuchenAvatar(String path) async {
    _luchenAvatar = path;
    (await SharedPreferences.getInstance()).setString('luchenAvatar', path);
    notifyListeners();
  }

  Future<void> updateUserAvatar(String path) async {
    _userAvatar = path;
    (await SharedPreferences.getInstance()).setString('userAvatar', path);
    notifyListeners();
  }

  Future<void> updateChatBackground(String path) async {
    _chatBackgroundImage = path;
    (await SharedPreferences.getInstance()).setString('chatBackgroundImage', path);
    notifyListeners();
  }

  Future<void> updateCity(String city) async {
    _city = city;
    (await SharedPreferences.getInstance()).setString('city', city);
    notifyListeners();
  }

  Future<void> setAutoLocation(bool value) async {
    _isAutoLocation = value;
    (await SharedPreferences.getInstance()).setBool('isAutoLocation', value);
    notifyListeners();
  }

  Future<void> setRemindersEnabled(bool value) async {
    _remindersEnabled = value;
    (await SharedPreferences.getInstance()).setBool('remindersEnabled', value);
    notifyListeners();
  }

  Future<void> updateAiModel(String model) async {
    _aiModel = model;
    (await SharedPreferences.getInstance()).setString('aiModel', model);
    notifyListeners();
  }
  
  Future<void> updateUserNickname(String name) async {
    _userNickname = name;
    (await SharedPreferences.getInstance()).setString('userNickname', name);
    notifyListeners();
  }
}
