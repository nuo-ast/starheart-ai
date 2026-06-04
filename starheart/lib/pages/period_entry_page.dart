import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';

class PeriodEntryPage extends StatefulWidget {
  const PeriodEntryPage({super.key});

  @override
  State<PeriodEntryPage> createState() => _PeriodEntryPageState();
}

class _PeriodEntryPageState extends State<PeriodEntryPage> {
  DateTime _startDate = DateTime.now().subtract(const Duration(days: 5));
  DateTime _endDate = DateTime.now();
  bool _isSaving = false;

  Future<void> _pickDate(bool isStart) async {
    final picked = await showDatePicker(
      context: context,
      initialDate: isStart ? _startDate : _endDate,
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
      builder: (context, child) {
        return Localizations.override(
          context: context,
          locale: const Locale('zh', 'CN'),
          child: child!,
        );
      },
    );
    if (picked != null) {
      setState(() {
        if (isStart) {
          _startDate = picked;
        } else {
          _endDate = picked;
        }
      });
    }
  }


  Future<void> _save() async {
    setState(() => _isSaving = true);
    final startStr = DateFormat('yyyy-MM-dd').format(_startDate);
    final endStr = DateFormat('yyyy-MM-dd').format(_endDate);

    try {
      await ApiService.addPeriodRecord(startStr, endStr);
      if (mounted) {
        Navigator.pop(context, true);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('经期记录已保存'),
            duration: Duration(seconds: 2),
          ),
        );
      }
    } catch (e) {
      setState(() => _isSaving = false);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('保存失败: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('经期记录')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          children: [
            ListTile(
              title: const Text('开始日期'),
              trailing: Text(DateFormat('yyyy-MM-dd').format(_startDate)),
              onTap: () => _pickDate(true),
            ),
            ListTile(
              title: const Text('结束日期'),
              trailing: Text(DateFormat('yyyy-MM-dd').format(_endDate)),
              onTap: () => _pickDate(false),
            ),
            const Padding(
              padding: EdgeInsets.all(16.0),
              child: Text('记录准确的日期有助于更精确地预测下次经期哦。', 
                style: TextStyle(color: Colors.grey, fontSize: 12)),
            ),
            const Spacer(),
            SizedBox(
              width: double.infinity,
              height: 50,
              child: ElevatedButton(
                style: ElevatedButton.styleFrom(backgroundColor: Colors.pink[300], foregroundColor: Colors.white),
                onPressed: _isSaving ? null : _save,
                child: Text(_isSaving ? '保存中...' : '确认保存'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
