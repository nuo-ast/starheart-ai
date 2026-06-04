// D:\starheart_code\starheart\test\widget_test.dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:starheart/main.dart';

void main() {
  testWidgets('App starts correctly', (WidgetTester tester) async {
    // 构建应用
    await tester.pumpWidget(const StarHeartApp());

    // 验证应用正常启动
    expect(find.text('首页'), findsOneWidget);
  });
}