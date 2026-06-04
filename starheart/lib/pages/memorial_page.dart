// D:\starheart_code\starheart\lib\pages\memorial_page.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';

class MemorialPage extends StatefulWidget {
  const MemorialPage({super.key});

  @override
  State<MemorialPage> createState() => _MemorialPageState();
}

class _MemorialPageState extends State<MemorialPage> {
  List<MemorialDay> memorials = [];
  bool _isAdding = false;
  final TextEditingController _titleController = TextEditingController();
  final TextEditingController _dateController = TextEditingController();
  bool _isYearCycle = true;

  @override
  void initState() {
    super.initState();
    _loadMemorials();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _dateController.dispose();
    super.dispose();
  }

  Future<void> _loadMemorials() async {
    try {
      final response = await ApiService.getMemorials();
      if (!mounted) return;
      setState(() {
        memorials = (response['data'] as List)
            .map((item) => MemorialDay.fromJson(item))
            .toList();
      });
    } catch (_) {
      // 静默失败
    }
  }

  Future<void> _addMemorial() async {
    final title = _titleController.text.trim();
    final date = _dateController.text.trim();

    if (title.isEmpty || date.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('请填写完整信息')),
      );
      return;
    }

    setState(() => _isAdding = true);

    try {
      // 修正：将 addMemorial 改为 createMemorial
      await ApiService.createMemorial(title, date);
      
      if (!mounted) return;

      setState(() {
        _titleController.clear();
        _dateController.clear();
        _isYearCycle = true;
        _isAdding = false;
      });
      _loadMemorials();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('纪念日已添加')),
      );
    } catch (_) {
      if (!mounted) return;
      setState(() => _isAdding = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('添加失败，请稍后重试')),
      );
    }
  }

  Future<void> _deleteMemorial(int id) async {
    try {
      await ApiService.deleteMemorial(id);
      if (!mounted) return;
      _loadMemorials();
    } catch (_) {
      // 静默失败
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('纪念日')),
      body: SingleChildScrollView(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              _buildAddMemorialCard(),
              const SizedBox(height: 16),
              const Text(
                '我的纪念日',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              if (memorials.isEmpty)
                const Center(child: Text('还没有纪念日，添加一个吧~'))
              else
                Column(
                  children: memorials.map((m) => _buildMemorialCard(m)).toList(),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildAddMemorialCard() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _titleController,
              decoration: const InputDecoration(labelText: '纪念日名称'),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _dateController,
              decoration: const InputDecoration(labelText: '日期 (YYYY-MM-DD)'),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                const Text('每年重复'),
                Checkbox(
                  value: _isYearCycle,
                  onChanged: (value) => setState(() => _isYearCycle = value!),
                ),
              ],
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: _isAdding ? null : _addMemorial,
              child: Text(_isAdding ? '添加中...' : '添加'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMemorialCard(MemorialDay memorial) {
    return Card(
      margin: const EdgeInsets.symmetric(vertical: 4),
      child: ListTile(
        leading: const Icon(Icons.calendar_today),
        title: Text(memorial.title),
        subtitle: Text('${memorial.targetDate} · ${memorial.daysUntil}天后'),
        trailing: IconButton(
          icon: const Icon(Icons.delete),
          onPressed: () => _deleteMemorial(memorial.id),
        ),
      ),
    );
  }
}

class MemorialDay {
  final int id;
  final String title;
  final String targetDate;
  final bool isYearCycle;
  final int remindDays;
  final int daysUntil;
  final String status;
  final DateTime createdAt;

  MemorialDay({
    required this.id,
    required this.title,
    required this.targetDate,
    required this.isYearCycle,
    required this.remindDays,
    required this.daysUntil,
    required this.status,
    required this.createdAt,
  });

  factory MemorialDay.fromJson(Map<String, dynamic> json) {
    return MemorialDay(
      id: json['id'],
      title: json['title'],
      targetDate: json['target_date'],
      isYearCycle: json['is_year_cycle'],
      remindDays: json['remind_days'],
      daysUntil: json['days_until'],
      status: json['status'],
      createdAt: DateTime.parse(json['created_at']),
    );
  }
}
