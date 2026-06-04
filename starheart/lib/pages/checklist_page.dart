// D:\starheart_code\starheart\lib\pages\checklist_page.dart
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';

class ChecklistPage extends StatefulWidget {
  const ChecklistPage({super.key});

  @override
  State<ChecklistPage> createState() => _ChecklistPageState();
}

class _ChecklistPageState extends State<ChecklistPage> {
  List<dynamic> memorials = [];
  List<dynamic> unfinishedTasks = [];
  List<dynamic> finishedTasks = [];
  bool _isUnfinishedExpanded = true;
  bool _isFinishedExpanded = false;

  @override
  void initState() {
    super.initState();
    _refreshData();
  }

  Future<void> _refreshData() async {
    try {
      final mResponse = await ApiService.getMemorials();
      final tResponse = await ApiService.getTaskList();
      setState(() {
        memorials = mResponse['data'] ?? [];
        List<dynamic> allTasks = tResponse['data'] ?? [];
        unfinishedTasks = allTasks.where((t) => t['is_checked'] == false).toList();
        finishedTasks = allTasks.where((t) => t['is_checked'] == true).toList();
      });
    } catch (e) {
      debugPrint('刷新失败: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFFAFAFA),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: const Text(
          '清单',
          style: TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w500,
            color: Color(0xFF4A4A4A),
            letterSpacing: 0.5,
          ),
        ),
        iconTheme: const IconThemeData(color: Color(0xFF6B6B6B), size: 20),
      ),
      body: RefreshIndicator(
        onRefresh: _refreshData,
        color: const Color(0xFFE8B4BC),
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // 1. 纪念日 (横向滑动)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('纪念日', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
                  IconButton(
                    icon: const Icon(Icons.add_circle_outline_rounded, size: 20),
                    onPressed: _showAddMemorialPage,
                  ),
                ],
              ),
              _buildMemorialRow(),
              const SizedBox(height: 20),
              // 2. 清单管理 (任务列表)
              const Text('清单管理', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
              const SizedBox(height: 10),
              _buildTaskGroup('待完成', unfinishedTasks, _isUnfinishedExpanded, (v) => setState(() => _isUnfinishedExpanded = v)),
              _buildTaskGroup('已完成', finishedTasks, _isFinishedExpanded, (v) => setState(() => _isFinishedExpanded = v), isFinished: true),
              const SizedBox(height: 80), // 为 FAB 留空
            ],
          ),
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _showAddTaskPage,
        child: const Icon(Icons.add_rounded),
      ),
    );
  }

  Widget _buildMemorialRow() {
    return SizedBox(
      height: 95,
      child: memorials.isEmpty
          ? const Center(child: Text('暂无纪念日', style: TextStyle(color: Color(0xFFB0B0B0), fontSize: 12)))
          : ListView.builder(
              scrollDirection: Axis.horizontal,
              itemCount: memorials.length,
              itemBuilder: (context, index) {
                final m = memorials[index];
                String displayText = m['countdown_text'] ?? '';
                String dateStr = m['target_date'] ?? '';
                
                String prefix = '';
                String days = '';
                String suffix = '';
                
                if (displayText.contains('已经')) {
                  prefix = '已经';
                  days = displayText.replaceAll('已经', '').replaceAll('天', '');
                  suffix = '天';
                } else if (displayText.contains('还有')) {
                  prefix = '还有';
                  days = displayText.replaceAll('还有', '').replaceAll('天', '');
                  suffix = '天';
                } else {
                  days = displayText;
                }
                
                return GestureDetector(
                  onLongPress: () => _confirmDelete(m['id'], true),
                  child: Container(
                    width: 120,
                    margin: const EdgeInsets.only(right: 8),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          m['title'] ?? '',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 12, color: Color(0xFF4A4A4A)),
                        ),
                        const SizedBox(height: 6),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.baseline,
                          textBaseline: TextBaseline.alphabetic,
                          children: [
                            if (prefix.isNotEmpty)
                              Text(
                                prefix,
                                style: const TextStyle(
                                  fontSize: 9,
                                  color: Color(0xFFB0B0B0),
                                  fontWeight: FontWeight.normal,
                                ),
                              ),
                            Text(
                              days,
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w500,
                                color: const Color(0xFFE8B4BC),
                              ),
                            ),
                            if (suffix.isNotEmpty)
                              Text(
                                suffix,
                                style: const TextStyle(
                                  fontSize: 9,
                                  color: Color(0xFFB0B0B0),
                                  fontWeight: FontWeight.normal,
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: 2),
                        Text(
                          dateStr,
                          style: const TextStyle(fontSize: 9, color: Color(0xFFB0B0B0)),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
    );
  }

  Widget _buildTaskGroup(String title, List<dynamic> tasks, bool expanded, Function(bool) onToggle, {bool isFinished = false}) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          ListTile(
            dense: true,
            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 0),
            onTap: () => onToggle(!expanded),
            title: Text('$title (${tasks.length})', style: const TextStyle(fontSize: 12, color: Color(0xFF6B6B6B))),
            trailing: Icon(expanded ? Icons.expand_more_rounded : Icons.chevron_right_rounded, size: 16, color: const Color(0xFFB0B0B0)),
          ),
          if (expanded)
            ...tasks.map((task) => ListTile(
                  dense: true,
                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 0),
                  leading: Checkbox(
                    value: task['is_checked'],
                    onChanged: (v) {
                      ApiService.updateTaskStatus(task['id'], v!);
                      _refreshData();
                    },
                    activeColor: const Color(0xFFE8B4BC),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
                  ),
                  title: Text(task['todo_title'], style: TextStyle(
                    decoration: isFinished ? TextDecoration.lineThrough : null, 
                    color: isFinished ? const Color(0xFFB0B0B0) : const Color(0xFF4A4A4A),
                    fontSize: 13,
                  )),
                  onLongPress: () => _confirmDelete(task['id'], false),
                )),
        ],
      ),
    );
  }

  // --- 模拟草图 3 的新建页面 ---
  void _showAddMemorialPage() {
    _showInputDialog('新建纪念日', '事件名称', (title, date) async {
      await ApiService.createMemorial(title, date);
      _refreshData();
    });
  }

  void _showAddTaskPage() {
    _showInputDialog('准备做什么？', '任务内容', (title, date) async {
      await ApiService.createTask(title, date);
      _refreshData();
    });
  }

  void _showInputDialog(String title, String hint, Function(String, String) onSave) {
    String name = '';
    DateTime date = DateTime.now();
    showDialog(
      context: context,
      builder: (context) => StatefulBuilder(builder: (context, setS) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              decoration: InputDecoration(
                hintText: hint,
                hintStyle: const TextStyle(color: Color(0xFFB0B0B0), fontSize: 13),
                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              ),
              style: const TextStyle(fontSize: 14, color: Color(0xFF4A4A4A)),
              onChanged: (v) => name = v,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                const Text('日期:', style: TextStyle(fontSize: 13, color: Color(0xFF6B6B6B))),
                TextButton(
                  onPressed: () async {
                    final p = await showDatePicker(context: context, initialDate: date, firstDate: DateTime(2000), lastDate: DateTime(2100));
                    if (p != null) setS(() => date = p);
                  },
                  child: Text(DateFormat('yyyy-MM-dd').format(date), style: const TextStyle(fontSize: 13, color: Color(0xFFE8B4BC))),
                ),
              ],
            )
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('取消', style: TextStyle(color: Color(0xFFB0B0B0)))),
          TextButton(onPressed: () { onSave(name, DateFormat('yyyy-MM-dd').format(date)); Navigator.pop(context); }, child: const Text('保存', style: TextStyle(color: Color(0xFFE8B4BC)))),
        ],
      )),
    );
  }

  void _confirmDelete(int id, bool isMemorial) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Text('确认删除？', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A))),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('取消', style: TextStyle(color: Color(0xFFB0B0B0)))),
          TextButton(onPressed: () async {
            isMemorial ? await ApiService.deleteMemorial(id) : await ApiService.deleteTask(id);
            Navigator.pop(context);
            _refreshData();
          }, child: const Text('删除', style: TextStyle(color: Color(0xFFFFB7B2)))),
        ],
      ),
    );
  }
}
