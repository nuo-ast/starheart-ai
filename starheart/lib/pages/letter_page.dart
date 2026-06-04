// D:\starheart_code\starheart\lib\pages\letter_page.dart
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';

class LetterPage extends StatefulWidget {
  const LetterPage({super.key});

  @override
  State<LetterPage> createState() => _LetterPageState();
}

class _LetterPageState extends State<LetterPage> {
  List<dynamic> letters = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchLetters();
  }

  Future<void> _fetchLetters() async {
    setState(() => _isLoading = true);
    try {
      final response = await ApiService.getLetterList();
      setState(() {
        letters = response['data'] ?? [];
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('信'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.pop(context),
        ),
        elevation: 0,
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: letters.length,
              itemBuilder: (context, index) {
                final letter = letters[index];
                final date = DateTime.parse(letter['created_at']);
                return GestureDetector(
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (context) => LetterDetailPage(letter: letter)),
                  ),
                  child: Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      border: Border.all(color: Colors.black12),
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          DateFormat('yyyy-MM-dd HH:mm').format(date),
                          style: const TextStyle(fontSize: 12, color: Colors.grey),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          letter['title'] ?? '无标题',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
      floatingActionButton: FloatingActionButton(
        onPressed: () async {
          final res = await Navigator.push(
            context,
            MaterialPageRoute(builder: (context) => const LetterComposePage()),
          );
          if (res == true) _fetchLetters();
        },
        child: const Icon(Icons.add),
      ),
    );
  }
}

// --- 写信页面 (按草图 5) ---
class LetterComposePage extends StatefulWidget {
  const LetterComposePage({super.key});

  @override
  State<LetterComposePage> createState() => _LetterComposePageState();
}

class _LetterComposePageState extends State<LetterComposePage> {
  final TextEditingController _titleController = TextEditingController();
  final TextEditingController _contentController = TextEditingController();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('写信')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _titleController,
              decoration: const InputDecoration(hintText: '点击输入事件名称'),
            ),
            const SizedBox(height: 16),
            Expanded(
              child: TextField(
                controller: _contentController,
                maxLines: null,
                decoration: const InputDecoration(hintText: '正文...', border: InputBorder.none),
              ),
            ),
            ElevatedButton(
              onPressed: () async {
                if (_titleController.text.isNotEmpty && _contentController.text.isNotEmpty) {
                  await ApiService.createLetter(_titleController.text, _contentController.text);
                  Navigator.pop(context, true);
                }
              },
              child: const Text('保存'),
            ),
          ],
        ),
      ),
    );
  }
}

// --- 详情页面 (按草图 5) ---
class LetterDetailPage extends StatelessWidget {
  final dynamic letter;
  const LetterDetailPage({super.key, required this.letter});

  @override
  Widget build(BuildContext context) {
    final date = DateTime.parse(letter['created_at']);
    return Scaffold(
      appBar: AppBar(title: const Text('信')),
      body: Column(
        children: [
          Expanded(
            flex: 2,
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(DateFormat('yyyy-MM-dd   HH:mm').format(date), style: const TextStyle(color: Colors.grey)),
                  const SizedBox(height: 10),
                  Text(letter['title'] ?? '', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 20),
                  Text(letter['content'] ?? '', style: const TextStyle(fontSize: 16, height: 1.6)),
                ],
              ),
            ),
          ),
          const Divider(height: 1),
          Expanded(
            flex: 1,
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(20),
              color: Colors.blueGrey[50],
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('路辰回信', style: TextStyle(fontWeight: FontWeight.bold, color: Colors.blueGrey)),
                  const SizedBox(height: 10),
                  Expanded(
                    child: SingleChildScrollView(
                      child: Text(letter['reply'] ?? '正在读信中...', style: const TextStyle(fontStyle: FontStyle.italic)),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
