// D:\starheart_code\starheart\lib\pages\home_page.dart
import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:intl/intl.dart';
import '../services/api_service.dart';
import '../services/notification_service.dart';
import 'sleep_entry_page.dart';
import 'period_entry_page.dart';

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  Map<String, dynamic>? weatherData;
  Map<String, dynamic>? sleepData;
  Map<String, dynamic>? periodData;
  List<dynamic> periodRecordsData = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadAllData();
  }

  Future<void> _loadAllData() async {
    setState(() => _isLoading = true);
    debugPrint('开始加载数据...');

    try {
      // 并行加载所有数据，添加超时控制
      final weatherFuture = ApiService.getWeather('天津').timeout(
        const Duration(seconds: 10),
        onTimeout: () => throw Exception('天气API超时'),
      );
      
      final sleepFuture = ApiService.getSleepWeeklyChart().timeout(
        const Duration(seconds: 10),
        onTimeout: () => throw Exception('睡眠API超时'),
      );
      
      final periodFuture = ApiService.getPeriodPredict().timeout(
        const Duration(seconds: 10),
        onTimeout: () => throw Exception('经期API超时'),
      );
      
      final periodRecordsFuture = ApiService.getPeriodRecords().timeout(
        const Duration(seconds: 10),
        onTimeout: () => throw Exception('经期记录API超时'),
      );

      // 等待所有请求完成
      final results = await Future.wait([
        weatherFuture.catchError((e) {
          debugPrint('天气加载失败: $e');
          return {'city': '天津', 'temperature': 0, 'weather': '未知', 'travel_tips': []};
        }),
        sleepFuture.catchError((e) {
          debugPrint('睡眠加载失败: $e');
          return {'chart_base64': '', 'data': [], 'daily': [], 'late_days': 0};
        }),
        periodFuture.catchError((e) {
          debugPrint('经期加载失败: $e');
          return {'average_cycle_days': 28, 'last_period_start': '', 'next_period_date': '', 'days_until_next': 0, 'status': '未知'};
        }),
        periodRecordsFuture.catchError((e) {
          debugPrint('经期记录加载失败: $e');
          return {'data': [], 'total': 0, 'page': 1, 'limit': 20};
        }),
      ]);

      setState(() {
        weatherData = results[0] as Map<String, dynamic>;
        sleepData = results[1] as Map<String, dynamic>;
        periodData = results[2] as Map<String, dynamic>;
        periodRecordsData = results[3]['data'] ?? [];
        _isLoading = false;
      });

      // 检查并发送提醒
      _checkAndShowReminders();
      
    } catch (e) {
      debugPrint('加载数据异常: $e');
      setState(() => _isLoading = false);
    }
  }

  void _checkAndShowReminders() {
    // 检查经期提醒
    if (periodData != null && periodData!['days_until_next'] != null) {
      final daysUntil = periodData!['days_until_next'] as int;
      if (daysUntil <= 3 && daysUntil >= 0) {
        String reminderText;
        if (daysUntil == 0) {
          reminderText = '今天预计是经期第一天，记得照顾好自己哦 ';
        } else if (daysUntil == 1) {
          reminderText = '明天预计来经期，提前准备一下吧 💕';
        } else {
          reminderText = '预计${daysUntil}天后来经期，注意保暖哦 🌺';
        }
        
        NotificationService.showNotification(
          id: 1001,
          title: '经期提醒',
          body: reminderText,
        );
      }
    }

    // 检查睡眠提醒
    if (sleepData != null && sleepData!['late_days'] != null) {
      final lateDays = sleepData!['late_days'] as int;
      if (lateDays > 0) {
        NotificationService.showNotification(
          id: 1002,
          title: '睡眠关怀',
          body: '最近有$lateDays天睡得比较晚，今晚早点休息吧 🌙',
        );
      }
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
          '主页',
          style: TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w500,
            color: Color(0xFF4A4A4A),
            letterSpacing: 0.5,
          ),
        ),
        iconTheme: const IconThemeData(color: Color(0xFF6B6B6B), size: 20),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(strokeWidth: 2))
          : SingleChildScrollView(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  _buildWeatherCard(),
                  const SizedBox(height: 12),
                  _buildSleepCard(),
                  const SizedBox(height: 12),
                  _buildPeriodCard(),
                ],
              ),
            ),
    );
  }

  // --- 天气卡片 (草图2) ---
  Widget _buildWeatherCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('天气', style: TextStyle(fontSize: 11, color: Color(0xFF999999))),
              Text('${DateFormat('HH:mm').format(DateTime.now())} 更新', style: const TextStyle(fontSize: 11, color: Color(0xFF999999))),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            weatherData?['city'] ?? '天津',
            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A)),
          ),
          const SizedBox(height: 4),
          Text(
            '${weatherData?['weather'] ?? '晴'}  ${weatherData?['temperature'] ?? '26'}°C',
            style: const TextStyle(fontSize: 18, color: Color(0xFF6B6B6B)),
          ),
        ],
      ),
    );
  }

  // --- 睡眠卡片 (草图2) ---
  Widget _buildSleepCard() {
    // 计算本周平均睡眠时长
    String avgSleepText = 'X时X分';
    if (sleepData != null && sleepData!['data'] != null) {
      List<dynamic> dailyData = sleepData!['data'];
      if (dailyData.isNotEmpty) {
        double totalHours = 0;
        int count = 0;
        for (var day in dailyData) {
          if (day['avg_duration'] != null) {
            totalHours += day['avg_duration'];
            count++;
          }
        }
        if (count > 0) {
          double avgHours = totalHours / count;
          int hours = avgHours.floor();
          int minutes = ((avgHours - hours) * 60).round();
          avgSleepText = '$hours时${minutes.toString().padLeft(2, '0')}分';
        }
      }
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('睡眠', style: TextStyle(fontWeight: FontWeight.w500, fontSize: 14, color: Color(0xFF4A4A4A))),
              IconButton(
                icon: const Icon(Icons.add_circle_outline_rounded, size: 18),
                onPressed: () => _showSleepEntryModal(),
              ),
            ],
          ),
          const SizedBox(height: 10),
          _buildSleepTimeline(),
          const SizedBox(height: 12),
          Row(
            children: [
              Text(
                '本周平均：$avgSleepText',
                style: const TextStyle(fontSize: 11, color: Color(0xFF6B6B6B)),
              ),
              const SizedBox(width: 16),
              Text(
                '熬夜：${sleepData != null && sleepData!.containsKey('late_days') ? sleepData!['late_days'] : '0'}日',
                style: TextStyle(
                  fontSize: 11,
                  color: (sleepData?['late_days'] ?? 0) > 0 ? const Color(0xFFFFB7B2) : const Color(0xFF999999),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          const Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('1:00后入睡算熬夜', style: TextStyle(fontSize: 10, color: Color(0xFFB0B0B0))),
              Text('建议 1:00-9:00', style: TextStyle(fontSize: 10, color: Color(0xFFB0B0B0))),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildSleepTimeline() {
    final now = DateTime.now();
    final days = List.generate(7, (index) {
      return now.subtract(Duration(days: 6 - index));
    });

    // 检查是否有睡眠数据
    if (sleepData == null || sleepData!['daily'] == null || sleepData!['daily'].isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(20),
          child: Text(
            '暂无睡眠数据\n点击右上角 + 添加记录',
            textAlign: TextAlign.center,
            style: TextStyle(color: Colors.grey, fontSize: 14),
          ),
        ),
      );
    }

    List<dynamic> dailyData = sleepData!['daily'];
    
    // 将 dailyData 转换为 Map，key 为日期字符串
    Map<String, Map<String, dynamic>> dataMap = {};
    for (var item in dailyData) {
      dataMap[item['date']] = item;
    }

    return Column(
      children: [
        // 每天的睡眠条
        ...List.generate(7, (index) {
          final dateStr = DateFormat('yyyy-MM-dd').format(days[index]);
          final dayName = DateFormat('MM/dd').format(days[index]);
          
          // 查找该日期是否有数据
          if (dataMap.containsKey(dateStr)) {
            final dayData = dataMap[dateStr]!;
            final sleepStart = dayData['sleep_start'] ?? '';
            final sleepEnd = dayData['sleep_end'] ?? '';
            return _buildSleepBar(dayName, sleepStart, sleepEnd);
          } else {
            // 没有数据的日期，显示灰色条
            return _buildSleepBar(dayName, '', '');
          }
        }),
        const SizedBox(height: 4),
        // 横轴时间刻度：22:00 到次日 14:00（放在日期下面）
        Row(
          children: [
            const SizedBox(width: 40),
            Expanded(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: const [
                  Text('22:00', style: TextStyle(fontSize: 10, color: Colors.grey)),
                  Text('02:00', style: TextStyle(fontSize: 10, color: Colors.grey)),
                  Text('06:00', style: TextStyle(fontSize: 10, color: Colors.grey)),
                  Text('10:00', style: TextStyle(fontSize: 10, color: Colors.grey)),
                  Text('14:00', style: TextStyle(fontSize: 10, color: Colors.grey)),
                ],
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildSleepBar(String dayName, String sleepStart, String sleepEnd) {
    // 如果时间为空，显示灰色占位条
    if (sleepStart.isEmpty || sleepEnd.isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(bottom: 4),
        child: Row(
          children: [
            SizedBox(
              width: 40,
              child: Text(dayName, style: const TextStyle(fontSize: 10, color: Colors.grey)),
            ),
            Expanded(
              child: Container(
                height: 20,
                decoration: BoxDecoration(
                  color: Colors.grey.shade100,
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
            ),
          ],
        ),
      );
    }

    // 将时间转换为位置（从22:00到次日14:00，共16小时）
    double timeToPosition(String time) {
      try {
        final parts = time.split(':');
        if (parts.length != 2) return 0.0;
        
        int hour = int.parse(parts[0]);
        int minute = int.parse(parts[1]);
        
        // 转换为从00:00开始的总分钟数
        int totalMinutes = hour * 60 + minute;
        
        // 基准点：22:00 = 1320分钟
        int baseMinutes = 22 * 60; // 1320
        
        // 计算相对位置
        int relativeMinutes = totalMinutes - baseMinutes;
        
        // 如果时间在22:00之前（次日的0-14点），加24小时
        if (relativeMinutes < 0) {
          relativeMinutes += 24 * 60;
        }
        
        // 范围是16小时（960分钟）
        double position = relativeMinutes / (16 * 60);
        
        debugPrint('时间转换: $time -> ${position.toStringAsFixed(2)} (relativeMinutes: $relativeMinutes)');
        
        return position.clamp(0.0, 1.0);
      } catch (e) {
        debugPrint('时间转换错误: $e, time: $time');
        return 0.0;
      }
    }
    
    double startPos = timeToPosition(sleepStart);
    double endPos = timeToPosition(sleepEnd);
    
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: Row(
        children: [
          SizedBox(
            width: 36,
            child: Text(dayName, style: const TextStyle(fontSize: 10, color: Color(0xFF999999))),
          ),
          Expanded(
            child: LayoutBuilder(
              builder: (context, constraints) {
                return Stack(
                  children: [
                    Container(
                      height: 18,
                      decoration: BoxDecoration(
                        color: const Color(0xFFF5F5F5),
                        borderRadius: BorderRadius.circular(9),
                      ),
                    ),
                    Positioned(
                      left: startPos * constraints.maxWidth,
                      right: (1 - endPos) * constraints.maxWidth,
                      child: Container(
                        height: 18,
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            colors: [const Color(0xFFE8B4BC).withOpacity(0.6), const Color(0xFFE8B4BC)],
                            begin: Alignment.centerLeft,
                            end: Alignment.centerRight,
                          ),
                          borderRadius: BorderRadius.circular(9),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  // --- 经期卡片 (草图2) ---
  Widget _buildPeriodCard() {
    DateTime currentMonth = DateTime.now();
    
    return StatefulBuilder(
      builder: (context, setState) {
        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('经期', style: TextStyle(fontWeight: FontWeight.w500, fontSize: 14, color: Color(0xFF4A4A4A))),
                  Row(
                    children: [
                      IconButton(
                        icon: const Icon(Icons.chevron_left_rounded, size: 20),
                        onPressed: () {
                          setState(() {
                            currentMonth = DateTime(currentMonth.year, currentMonth.month - 1);
                          });
                        },
                      ),
                      Text(
                        '${currentMonth.year}年${currentMonth.month}月',
                        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500, color: Color(0xFF4A4A4A)),
                      ),
                      IconButton(
                        icon: const Icon(Icons.chevron_right_rounded, size: 20),
                        onPressed: () {
                          setState(() {
                            currentMonth = DateTime(currentMonth.year, currentMonth.month + 1);
                          });
                        },
                      ),
                      IconButton(
                        icon: const Icon(Icons.add_circle_outline_rounded, size: 18),
                        onPressed: () => _showPeriodEntryModal(),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 10),
              _buildPeriodCalendar(currentMonth),
              const SizedBox(height: 12),
              Text(
                '距下次经期：${periodData?['next_period_date'] ?? 'X月X日'} (${periodData?['days_until_next'] ?? 'X'}天)',
                style: const TextStyle(fontSize: 12, color: Color(0xFF6B6B6B)),
              ),
              const SizedBox(height: 4),
              Text(
                '上次经期：${periodData?['last_period_start'] ?? '暂无记录'}${periodData?['duration'] != null ? ' 起 (${periodData!['duration']}天)' : ''}',
                style: const TextStyle(fontSize: 11, color: Color(0xFF999999)),
              ),
              const SizedBox(height: 4),
              Text(
                '平均周期：${periodData?['average_cycle_days'] ?? 'X'}天',
                style: const TextStyle(fontSize: 11, color: Color(0xFF999999)),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildPeriodCalendar(DateTime month) {
    // 获取该月的第一天和最后一天
    DateTime firstDay = DateTime(month.year, month.month, 1);
    DateTime lastDay = DateTime(month.year, month.month + 1, 0);
    
    // 计算第一天是星期几（0=周一，6=周日）
    int firstWeekday = firstDay.weekday - 1;
    int totalDays = lastDay.day;
    
    debugPrint('构建经期日历: ${month.year}年${month.month}月');
    debugPrint('经期记录数据: $periodRecordsData');
    
    // 解析经期记录和预测
    Set<int> periodDays = {};
    Set<int> predictedDays = {};
    
    // 解析历史经期记录
    for (var record in periodRecordsData) {
      try {
        String startDate = record['start_date'];
        String? endDate = record['end_date'];
        
        // 确保日期格式正确
        if (startDate == null || startDate.isEmpty) continue;
        
        DateTime start = DateTime.parse(startDate);
        DateTime end = endDate != null && endDate.isNotEmpty 
            ? DateTime.parse(endDate) 
            : start.add(const Duration(days: 4));
        
        debugPrint('解析经期记录: $startDate 到 $endDate');
        
        // 标记该月内的所有经期日
        DateTime current = start;
        while (current.isBefore(end.add(const Duration(days: 1)))) {
          if (current.year == month.year && current.month == month.month) {
            periodDays.add(current.day);
            debugPrint('添加经期日: ${current.day}');
          }
          current = current.add(const Duration(days: 1));
        }
      } catch (e) {
        debugPrint('解析经期记录失败: $e, record: $record');
      }
    }
    
    // 解析预测的下次经期
    if (periodData != null && periodData!['next_period_date'] != null) {
      try {
        String nextPeriodStr = periodData!['next_period_date'];
        if (nextPeriodStr != null && nextPeriodStr.isNotEmpty) {
          DateTime nextPeriod = DateTime.parse(nextPeriodStr);
          debugPrint('预测下次经期: $nextPeriodStr');
          
          // 假设经期为5天
          for (int i = 0; i < 5; i++) {
            DateTime day = nextPeriod.add(Duration(days: i));
            if (day.year == month.year && day.month == month.month) {
              predictedDays.add(day.day);
              debugPrint('添加预测经期日: ${day.day}');
            }
          }
        }
      } catch (e) {
        debugPrint('解析预测经期失败: $e');
      }
    }
    
    debugPrint('最终经期日: $periodDays');
    debugPrint('预测经期日: $predictedDays');
    
    return Column(
      children: [
        // 星期标题
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 7,
            childAspectRatio: 1,
            mainAxisSpacing: 6,
            crossAxisSpacing: 6,
          ),
          itemCount: 7,
          itemBuilder: (context, index) {
            const weekDays = ['一', '二', '三', '四', '五', '六', '日'];
            return Center(
              child: Text(
                weekDays[index],
                style: const TextStyle(fontSize: 10, color: Color(0xFFB0B0B0)),
              ),
            );
          },
        ),
        const SizedBox(height: 6),
        // 日期网格
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 7,
            childAspectRatio: 1,
            mainAxisSpacing: 6,
            crossAxisSpacing: 6,
          ),
          itemCount: firstWeekday + totalDays,
          itemBuilder: (context, index) {
            if (index < firstWeekday) {
              return const SizedBox.shrink();
            }
            
            int day = index - firstWeekday + 1;
            bool isPeriod = periodDays.contains(day);
            bool isPredicted = predictedDays.contains(day);
            
            return GestureDetector(
              onTap: () => _togglePeriodDay(month.year, month.month, day, isPeriod),
              child: Container(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isPeriod ? const Color(0xFFE8B4BC).withOpacity(0.2) : const Color(0xFFF8F8F8),
                  border: isPredicted 
                    ? Border.all(color: const Color(0xFFE8B4BC), width: 1)
                    : null,
                ),
                child: Center(
                  child: Text(
                    '$day',
                    style: TextStyle(
                      fontSize: 11,
                      color: isPeriod || isPredicted ? const Color(0xFFE8B4BC) : const Color(0xFF6B6B6B),
                      fontWeight: isPeriod ? FontWeight.w500 : FontWeight.normal,
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ],
    );
  }

  Future<void> _togglePeriodDay(int year, int month, int day, bool isCurrentlyMarked) async {
    DateTime selectedDate = DateTime(year, month, day);
    String dateStr = DateFormat('yyyy-MM-dd').format(selectedDate);
    
    String message = isCurrentlyMarked
        ? '要将$month月$day日取消月经日吗？'
        : '要将$month月$day日设置为月经日吗？';
    
    bool? confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('确认操作'),
        content: Text(message),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('取消'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('确定'),
          ),
        ],
      ),
    );
    
    if (confirm == true) {
      try {
        if (isCurrentlyMarked) {
          // 取消标记：找到对应的记录并删除
          for (var record in periodRecordsData) {
            String startDate = record['start_date'];
            String? endDate = record['end_date'];
            
            DateTime start = DateTime.parse(startDate);
            DateTime end = endDate != null ? DateTime.parse(endDate) : start.add(const Duration(days: 4));
            
            // 如果该记录包含选中的日期
            if (selectedDate.isAfter(start.subtract(const Duration(seconds: 1))) && 
                selectedDate.isBefore(end.add(const Duration(days: 1)))) {
              int recordId = record['id'];
              await ApiService.deletePeriodRecord(recordId);
              break;
            }
          }
          _loadAllData();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: const Text('已删除经期记录'),
              backgroundColor: const Color(0xFF6B6B6B),
              duration: const Duration(seconds: 2),
              behavior: SnackBarBehavior.floating,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
          );
        } else {
          // 添加标记：调用后端API
          await ApiService.addPeriodRecord(dateStr, dateStr);
          _loadAllData();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: const Text('已添加经期记录'),
              backgroundColor: const Color(0xFF6B6B6B),
              duration: const Duration(seconds: 2),
              behavior: SnackBarBehavior.floating,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
          );
        }
      } catch (e) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('操作失败: $e'),
            backgroundColor: const Color(0xFFFFB7B2),
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ),
        );
      }
    }
  }

  Future<void> _showPeriodEntryModal() async {
    DateTime startDate = DateTime.now().subtract(const Duration(days: 5));
    DateTime endDate = DateTime.now();
    bool isSaving = false;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setState) {
            return Container(
              decoration: const BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
              ),
              padding: EdgeInsets.only(
                bottom: MediaQuery.of(context).viewInsets.bottom,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            const Text(
                              '经期记录',
                              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w500),
                            ),
                            IconButton(
                              icon: const Icon(Icons.close, size: 20),
                              onPressed: () => Navigator.pop(context),
                            ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        ListTile(
                          title: const Text('开始日期'),
                          trailing: Text(DateFormat('yyyy-MM-dd').format(startDate)),
                          onTap: () async {
                            final picked = await showDatePicker(
                              context: context,
                              initialDate: startDate,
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
                              setState(() => startDate = picked);
                            }
                          },
                        ),
                        ListTile(
                          title: const Text('结束日期'),
                          trailing: Text(DateFormat('yyyy-MM-dd').format(endDate)),
                          onTap: () async {
                            final picked = await showDatePicker(
                              context: context,
                              initialDate: endDate,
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
                              setState(() => endDate = picked);
                            }
                          },
                        ),
                        const Padding(
                          padding: EdgeInsets.all(16.0),
                          child: Text(
                            '记录准确的日期有助于更精确地预测下次经期哦。',
                            style: TextStyle(color: Colors.grey, fontSize: 12),
                          ),
                        ),
                        SizedBox(
                          width: double.infinity,
                          height: 50,
                          child: ElevatedButton(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: Colors.pink[300],
                              foregroundColor: Colors.white,
                            ),
                            onPressed: isSaving
                                ? null
                                : () async {
                                    setState(() => isSaving = true);
                                    final startStr = DateFormat('yyyy-MM-dd').format(startDate);
                                    final endStr = DateFormat('yyyy-MM-dd').format(endDate);

                                    try {
                                      await ApiService.addPeriodRecord(startStr, endStr);
                                      if (mounted) {
                                        Navigator.pop(context);
                                        _loadAllData();
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          const SnackBar(
                                            content: Text('经期记录已保存'),
                                            duration: Duration(seconds: 2),
                                          ),
                                        );
                                      }
                                    } catch (e) {
                                      setState(() => isSaving = false);
                                      if (mounted) {
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          SnackBar(content: Text('保存失败: $e')),
                                        );
                                      }
                                    }
                                  },
                            child: Text(isSaving ? '保存中...' : '确认保存'),
                          ),
                        ),
                        const SizedBox(height: 20),
                      ],
                    ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  Future<void> _showSleepEntryModal() async {
    DateTime selectedDate = DateTime.now();
    TimeOfDay sleepTime = const TimeOfDay(hour: 23, minute: 0);
    TimeOfDay wakeTime = const TimeOfDay(hour: 7, minute: 0);
    bool isSaving = false;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setState) {
            return Container(
              decoration: const BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
              ),
              padding: EdgeInsets.only(
                bottom: MediaQuery.of(context).viewInsets.bottom,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            const Text(
                              '记录睡眠',
                              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w500),
                            ),
                            IconButton(
                              icon: const Icon(Icons.close, size: 20),
                              onPressed: () => Navigator.pop(context),
                            ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        ListTile(
                          title: const Text('日期'),
                          subtitle: const Text('选择入睡的日期'),
                          trailing: Text(DateFormat('yyyy-MM-dd').format(selectedDate)),
                          onTap: () async {
                            final picked = await showDatePicker(
                              context: context,
                              initialDate: selectedDate,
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
                              setState(() => selectedDate = picked);
                            }
                          },
                        ),
                        const Divider(),
                        ListTile(
                          title: const Text('入睡时间'),
                          subtitle: const Text('22:00 - 次日 09:00'),
                          trailing: Text(sleepTime.format(context)),
                          onTap: () async {
                            final TimeOfDay? picked = await showDialog<TimeOfDay>(
                              context: context,
                              builder: (context) {
                                return _CupertinoTimePicker(
                                  initialTime: sleepTime,
                                );
                              },
                            );
                            if (picked != null) {
                              setState(() => sleepTime = picked);
                            }
                          },
                        ),
                        ListTile(
                          title: const Text('起床时间'),
                          subtitle: const Text('06:00 - 14:00'),
                          trailing: Text(wakeTime.format(context)),
                          onTap: () async {
                            final TimeOfDay? picked = await showDialog<TimeOfDay>(
                              context: context,
                              builder: (context) {
                                return _CupertinoTimePicker(
                                  initialTime: wakeTime,
                                );
                              },
                            );
                            if (picked != null) {
                              setState(() => wakeTime = picked);
                            }
                          },
                        ),
                        const SizedBox(height: 16),
                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: Colors.blue.shade50,
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Row(
                            children: [
                              const Icon(Icons.info_outline, color: Colors.blue, size: 20),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  '如果入睡时间晚于起床时间，系统将自动识别为跨天睡眠',
                                  style: TextStyle(fontSize: 12, color: Colors.blue.shade800),
                                ),
                              ),
                            ],
                          ),
                        ),
                        SizedBox(
                          width: double.infinity,
                          height: 50,
                          child: ElevatedButton(
                            style: ElevatedButton.styleFrom(
                              backgroundColor: Colors.blue,
                              foregroundColor: Colors.white,
                            ),
                            onPressed: isSaving
                                ? null
                                : () async {
                                    setState(() => isSaving = true);
                                    final dateStr = DateFormat('yyyy-MM-dd').format(selectedDate);
                                    final startStr = '${sleepTime.hour.toString().padLeft(2, '0')}:${sleepTime.minute.toString().padLeft(2, '0')}';
                                    final endStr = '${wakeTime.hour.toString().padLeft(2, '0')}:${wakeTime.minute.toString().padLeft(2, '0')}';

                                    try {
                                      await ApiService.addSleepRecord(dateStr, startStr, endStr);
                                      if (mounted) {
                                        Navigator.pop(context);
                                        _loadAllData();
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          const SnackBar(
                                            content: Text('睡眠记录已保存'),
                                            duration: Duration(seconds: 2),
                                          ),
                                        );
                                      }
                                    } catch (e) {
                                      setState(() => isSaving = false);
                                      if (mounted) {
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          SnackBar(content: Text('保存失败: $e')),
                                        );
                                      }
                                    }
                                  },
                            child: Text(isSaving ? '保存中...' : '确认保存'),
                          ),
                        ),
                        const SizedBox(height: 20),
                      ],
                    ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }
}

class _CupertinoTimePicker extends StatefulWidget {
  final TimeOfDay initialTime;

  const _CupertinoTimePicker({required this.initialTime});

  @override
  State<_CupertinoTimePicker> createState() => _CupertinoTimePickerState();
}

class _CupertinoTimePickerState extends State<_CupertinoTimePicker> {
  late int selectedHour;
  late int selectedMinute;
  late bool isAM;

  @override
  void initState() {
    super.initState();
    selectedHour = widget.initialTime.hour;
    selectedMinute = widget.initialTime.minute;
    isAM = selectedHour < 12;
    if (selectedHour == 0) {
      selectedHour = 12;
    } else if (selectedHour > 12) {
      selectedHour = selectedHour - 12;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      child: Container(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              '选择时间',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w500),
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                SizedBox(
                  width: 60,
                  height: 150,
                  child: ListWheelScrollView.useDelegate(
                    itemExtent: 50,
                    physics: const FixedExtentScrollPhysics(),
                    onSelectedItemChanged: (index) {
                      setState(() {
                        isAM = index == 0;
                      });
                    },
                    childDelegate: ListWheelChildBuilderDelegate(
                      builder: (context, index) {
                        return Center(
                          child: Text(
                            index == 0 ? '上午' : '下午',
                            style: TextStyle(
                              fontSize: index == (isAM ? 0 : 1) ? 20 : 16,
                              fontWeight: index == (isAM ? 0 : 1) ? FontWeight.w500 : FontWeight.normal,
                              color: index == (isAM ? 0 : 1) ? Theme.of(context).primaryColor : Colors.grey,
                            ),
                          ),
                        );
                      },
                      childCount: 2,
                    ),
                  ),
                ),
                const SizedBox(width: 20),
                SizedBox(
                  width: 80,
                  height: 150,
                  child: ListWheelScrollView.useDelegate(
                    itemExtent: 50,
                    physics: const FixedExtentScrollPhysics(),
                    onSelectedItemChanged: (index) {
                      setState(() {
                        selectedHour = index + 1;
                      });
                    },
                    childDelegate: ListWheelChildBuilderDelegate(
                      builder: (context, index) {
                        return Center(
                          child: Text(
                            '${index + 1}'.padLeft(2, '0'),
                            style: TextStyle(
                              fontSize: index + 1 == selectedHour ? 24 : 18,
                              fontWeight: index + 1 == selectedHour ? FontWeight.w500 : FontWeight.normal,
                              color: index + 1 == selectedHour ? Theme.of(context).primaryColor : Colors.grey,
                            ),
                          ),
                        );
                      },
                      childCount: 12,
                    ),
                  ),
                ),
                const Text(
                  ':',
                  style: TextStyle(fontSize: 24, fontWeight: FontWeight.w500),
                ),
                SizedBox(
                  width: 80,
                  height: 150,
                  child: ListWheelScrollView.useDelegate(
                    itemExtent: 50,
                    physics: const FixedExtentScrollPhysics(),
                    onSelectedItemChanged: (index) {
                      setState(() {
                        selectedMinute = index;
                      });
                    },
                    childDelegate: ListWheelChildBuilderDelegate(
                      builder: (context, index) {
                        return Center(
                          child: Text(
                            index.toString().padLeft(2, '0'),
                            style: TextStyle(
                              fontSize: index == selectedMinute ? 24 : 18,
                              fontWeight: index == selectedMinute ? FontWeight.w500 : FontWeight.normal,
                              color: index == selectedMinute ? Theme.of(context).primaryColor : Colors.grey,
                            ),
                          ),
                        );
                      },
                      childCount: 60,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('取消'),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () {
                    int hour24 = selectedHour;
                    if (!isAM && hour24 != 12) {
                      hour24 += 12;
                    } else if (isAM && hour24 == 12) {
                      hour24 = 0;
                    }
                    Navigator.pop(
                      context,
                      TimeOfDay(hour: hour24, minute: selectedMinute),
                    );
                  },
                  child: const Text('确定'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
