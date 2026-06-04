// D:\starheart_code\starheart\lib\services\api_service.dart
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';

const String baseUrl = 'http://47.93.153.191:8000';

class ApiService {
  static Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      };

  // --- 1. 聊天模块 (/api/chat) ---
  static Future<Map<String, dynamic>> sendMessage(String content) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/chat/send?content=${Uri.encodeComponent(content)}'),
      headers: _headers,
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getChatHistory() async {
    final response = await http.get(Uri.parse('$baseUrl/api/chat/history'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> pollNewMessages({String? lastTime}) async {
    String url = '$baseUrl/api/chat/poll';
    if (lastTime != null && lastTime.isNotEmpty) {
      url += '?last_time=${Uri.encodeComponent(lastTime)}';
    }
    final response = await http.get(Uri.parse(url));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> sendImage(File imageFile) async {
    var request = http.MultipartRequest('POST', Uri.parse('$baseUrl/api/chat/send_image'));
    request.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    var streamedResponse = await request.send();
    var response = await http.Response.fromStream(streamedResponse);
    return json.decode(utf8.decode(response.bodyBytes));
  }

  // --- 2. 长信件模块 (/api/letter) ---
  static Future<Map<String, dynamic>> createLetter(String title, String content) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/letter/create'),
      headers: _headers,
      body: jsonEncode({'title': title, 'content': content}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getLetterList({int page = 1, int size = 10}) async {
    final response = await http.get(Uri.parse('$baseUrl/api/letter/list?page=$page&size=$size'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getLetterDetail(int id) async {
    final response = await http.get(Uri.parse('$baseUrl/api/letter/$id'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getLetterDraft() async {
    final response = await http.get(Uri.parse('$baseUrl/api/letter/draft'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<void> clearLetterDraft() async {
    await http.delete(Uri.parse('$baseUrl/api/letter/draft'));
  }

  // --- 3. 用户模块 (/api/user) ---
  static Future<Map<String, dynamic>> getUserProfile() async {
    final response = await http.get(Uri.parse('$baseUrl/api/user/profile'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> uploadUserAvatar(File imageFile) async {
    var request = http.MultipartRequest('POST', Uri.parse('$baseUrl/api/user/avatar/upload'));
    request.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    var streamedResponse = await request.send();
    var response = await http.Response.fromStream(streamedResponse);
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> uploadLuchenAvatar(File imageFile) async {
    var request = http.MultipartRequest('POST', Uri.parse('$baseUrl/api/user/luchen/avatar/upload'));
    request.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    var streamedResponse = await request.send();
    var response = await http.Response.fromStream(streamedResponse);
    return json.decode(utf8.decode(response.bodyBytes));
  }

  // --- 4. 任务模块 (/api/task) ---
  static Future<Map<String, dynamic>> getTaskList() async {
    final response = await http.get(Uri.parse('$baseUrl/api/task/'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> createTask(String title, String date) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/task/'),
      headers: _headers,
      body: jsonEncode({'todo_title': title, 'plan_date': date}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<void> updateTaskStatus(int id, bool isChecked) async {
    await http.put(
      Uri.parse('$baseUrl/api/task/$id/status?is_checked=$isChecked'),
      headers: _headers,
    );
  }

  static Future<void> deleteTask(int id) async {
    await http.delete(Uri.parse('$baseUrl/api/task/$id'));
  }

  // --- 5. 纪念日模块 (/api/memorial) ---
  static Future<Map<String, dynamic>> getMemorials() async {
    final response = await http.get(Uri.parse('$baseUrl/api/memorial/'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> createMemorial(String title, String date) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/memorial/'),
      headers: _headers,
      body: jsonEncode({'title': title, 'target_date': date}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<void> deleteMemorial(int id) async {
    await http.delete(Uri.parse('$baseUrl/api/memorial/$id'));
  }

  // --- 6. 健康模块 ---
  static Future<Map<String, dynamic>> getWeather(String city) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/api/health/weather?city=${Uri.encodeComponent(city)}'),
      ).timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        return json.decode(utf8.decode(response.bodyBytes));
      } else {
        throw Exception('HTTP ${response.statusCode}');
      }
    } catch (e) {
      debugPrint('天气API请求失败: $e');
      return {
        'city': city,
        'temperature': 0,
        'weather': '连接失败',
        'travel_tips': ['请检查网络连接']
      };
    }
  }

  static Future<Map<String, dynamic>> addSleepRecord(String date, String startTime, String endTime) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/health/sleep'),
      headers: _headers,
      body: jsonEncode({'date': date, 'start_time': startTime, 'end_time': endTime}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getSleepWeeklyChart() async {
    final response = await http.get(Uri.parse('$baseUrl/api/health/sleep/weekly-chart'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> addPeriodRecord(String startDate, String endDate) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/health/period'),
      headers: _headers,
      body: jsonEncode({'start_date': startDate, 'end_date': endDate}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getPeriodPredict() async {
    final response = await http.get(Uri.parse('$baseUrl/api/health/period/predict'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> getPeriodRecords() async {
    final response = await http.get(Uri.parse('$baseUrl/api/health/period'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<void> deletePeriodRecord(int id) async {
    final response = await http.delete(Uri.parse('$baseUrl/api/health/period/$id'));
    if (response.statusCode != 200) {
      throw Exception('删除失败: HTTP ${response.statusCode}');
    }
  }

  // --- 7. 设置模块 ---
  static Future<Map<String, dynamic>> getSettings() async {
    final response = await http.get(Uri.parse('$baseUrl/api/settings'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> updateSettings(Map<String, dynamic> settings) async {
    final response = await http.put(Uri.parse('$baseUrl/api/settings'), headers: _headers, body: jsonEncode(settings));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  // --- 8. 游戏模块 ---
  static Future<Map<String, dynamic>> startMinesweeper() async {
    final response = await http.post(Uri.parse('$baseUrl/api/game/minesweeper/start'));
    return json.decode(utf8.decode(response.bodyBytes));
  }

  static Future<Map<String, dynamic>> clickMineField(int x, int y) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/game/minesweeper/click'),
      headers: _headers,
      body: jsonEncode({'x': x, 'y': y}),
    );
    return json.decode(utf8.decode(response.bodyBytes));
  }
}
