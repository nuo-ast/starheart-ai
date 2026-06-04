// D:\starheart_code\starheart\lib\pages\game_page.dart
import 'package:flutter/material.dart';
import '../services/api_service.dart';

class GamePage extends StatefulWidget {
  const GamePage({super.key});

  @override
  State<GamePage> createState() => _GamePageState();
}

class _GamePageState extends State<GamePage> {
  List<List<dynamic>> grid = [];
  bool _isLoading = true;
  String _status = '进行中';

  @override
  void initState() {
    super.initState();
    _startGame();
  }

  Future<void> _startGame() async {
    setState(() => _isLoading = true);
    try {
      final response = await ApiService.startMinesweeper();
      setState(() {
        // 假设后端返回一个二维数组表示棋盘状态
        grid = List<List<dynamic>>.from(response['data']['grid']);
        _status = '进行中';
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _handleCellClick(int x, int y) async {
    if (_status != '进行中') return;

    try {
      final response = await ApiService.clickMineField(x, y);
      setState(() {
        grid = List<List<dynamic>>.from(response['data']['grid']);
        _status = response['data']['status']; // 'won', 'lost', 'ongoing'
      });

      if (_status == 'lost') {
        _showGameOverDialog('踩到雷了！', Colors.red);
      } else if (_status == 'won') {
        _showGameOverDialog('你赢了！路辰为你感到骄傲。', Colors.green);
      }
    } catch (e) {
      // 错误处理
    }
  }

  void _showGameOverDialog(String title, Color color) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title, style: TextStyle(color: color)),
        actions: [
          TextButton(onPressed: () {
            Navigator.pop(context);
            _startGame();
          }, child: const Text('再来一局')),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('星间扫雷')),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: Colors.blueGrey[50],
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Column(
                      children: List.generate(grid.length, (x) {
                        return Row(
                          mainAxisSize: MainAxisSize.min,
                          children: List.generate(grid[x].length, (y) {
                            return _buildCell(x, y, grid[x][y]);
                          }),
                        );
                      }),
                    ),
                  ),
                  const SizedBox(height: 20),
                  Text('状态: $_status'),
                  const SizedBox(height: 20),
                  ElevatedButton(onPressed: _startGame, child: const Text('重开游戏')),
                ],
              ),
            ),
    );
  }

  Widget _buildCell(int x, int y, dynamic value) {
    // value 定义: -1: 未点击, -2: 雷, 0-8: 周围雷数
    return GestureDetector(
      onTap: () => _handleCellClick(x, y),
      child: Container(
        width: 35,
        height: 35,
        margin: const EdgeInsets.all(2),
        decoration: BoxDecoration(
          color: value == -1 ? Colors.blue[100] : Colors.white,
          borderRadius: BorderRadius.circular(4),
          border: Border.all(color: Colors.blueGrey[100]!),
        ),
        alignment: Alignment.center,
        child: _getCellContent(value),
      ),
    );
  }

  Widget _getCellContent(dynamic value) {
    if (value == -1) return const SizedBox();
    if (value == -2) return const Icon(Icons.brightness_7, size: 20, color: Colors.red);
    if (value == 0) return const SizedBox();
    return Text('$value', style: const TextStyle(fontWeight: FontWeight.bold));
  }
}
