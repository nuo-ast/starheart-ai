// D:\starheart_code\starheart\lib\pages\chat_page.dart
import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:image_picker/image_picker.dart';
import 'dart:convert';
import 'dart:io';
import '../providers/app_state.dart';
import '../services/api_service.dart';
import '../services/notification_service.dart';
import 'package:go_router/go_router.dart';

class ChatPage extends StatefulWidget {
  const ChatPage({super.key});

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final TextEditingController _controller = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final ImagePicker _picker = ImagePicker();
  List<Map<String, dynamic>> messages = [];
  bool _isLoading = false;
  int _lastMessageId = 0;
  Set<String> _processedMessageIds = {};
  String _lastPollTime = '';

  @override
  void initState() {
    super.initState();
    _initializeChat();
    Future.delayed(const Duration(seconds: 2), () {
      if (mounted) {
        _pollTimer();
      }
    });
  }

  Future<void> _initializeChat() async {
    await _loadProcessedMessageIds();
    await _loadHistory();
  }

  @override
  void dispose() {
    _controller.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _loadProcessedMessageIds() async {
    final prefs = await SharedPreferences.getInstance();
    final idsString = prefs.getString('processed_message_ids');
    if (idsString != null) {
      setState(() {
        _processedMessageIds = Set<String>.from(jsonDecode(idsString));
      });
    }
  }

  Future<void> _saveProcessedMessageIds() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('processed_message_ids', jsonEncode(_processedMessageIds.toList()));
  }

  Future<void> _pollTimer() async {
    await _checkNewMessages();
    if (mounted) {
      Future.delayed(const Duration(seconds: 3), () {
        if (mounted) {
          _pollTimer();
        }
      });
    }
  }

  Future<void> _checkNewMessages() async {
    try {
      final response = await ApiService.pollNewMessages(lastTime: _lastPollTime);
      
      if (response['messages'] != null) {
        final newMessages = response['messages'] as List;
        
        List<Map<String, dynamic>> addedMessages = [];
        bool hasNewMessages = false;
        
        for (var msg in newMessages) {
          String msgId = msg['id']?.toString() ?? '';
          String content = msg['content'] ?? '';
          String sender = msg['sender'] ?? '';
          String timestamp = msg['timestamp'] ?? msg['created_at'] ?? '';
          
          if (!_processedMessageIds.contains(msgId)) {
            hasNewMessages = true;
            _processedMessageIds.add(msgId);
            
            if (sender == 'ai' || sender == 'agent') {
              final sentences = _splitIntoSentences(content);
              
              for (int i = 0; i < sentences.length; i++) {
                final subMsgId = '${msgId}_part$i';
                addedMessages.add({
                  'sender': 'agent',
                  'content': sentences[i],
                  'timestamp': timestamp,
                  'id': subMsgId,
                });
                
                _processedMessageIds.add(subMsgId);
              }
            } else {
              addedMessages.add({
                'sender': sender,
                'content': content,
                'timestamp': timestamp,
                'id': msgId,
              });
            }
          }
        }
        
        if (addedMessages.isNotEmpty) {
          setState(() {
            messages.addAll(addedMessages);
            
            messages.sort((a, b) {
              String timeA = a['timestamp'] ?? '';
              String timeB = b['timestamp'] ?? '';
              if (timeA == timeB) {
                String idA = a['id'] ?? '';
                String idB = b['id'] ?? '';
                return idA.compareTo(idB);
              }
              return timeA.compareTo(timeB);
            });
          });
          
          _scrollToBottom();
          
          if (hasNewMessages) {
            await _saveProcessedMessageIds();
            await NotificationService.showNotification(
              id: DateTime.now().millisecondsSinceEpoch ~/ 1000,
              title: Provider.of<AppState>(context, listen: false).luchenRemark,
              body: addedMessages.last['content'] ?? '新消息',
            );
          }
        }
        
        String serverTime = response['current_time'] ?? '';
        if (serverTime.isNotEmpty && serverTime.compareTo(_lastPollTime) > 0) {
          setState(() {
            _lastPollTime = serverTime;
          });
          await _saveProcessedMessageIds();
        }
      }
    } catch (e) {
      debugPrint('轮询消息失败: $e');
    }
  }

  Future<void> _loadHistory() async {
    final response = await ApiService.getChatHistory();
    setState(() {
      List<dynamic> rawMessages = response['data'] ?? [];
      messages.clear();
      
      List<Map<String, dynamic>> tempMessages = [];
      
      for (var msg in rawMessages) {
        String content = msg['content'] ?? '';
        String msgId = msg['id']?.toString() ?? '';
        String sender = msg['sender'] ?? '';
        String timestamp = msg['timestamp'] ?? msg['created_at'] ?? '';
        
        if (msgId.isNotEmpty) {
          int msgIdInt = int.tryParse(msgId) ?? 0;
          if (msgIdInt > _lastMessageId) {
            _lastMessageId = msgIdInt;
          }
        }
        
        if (sender == 'ai' || sender == 'agent') {
          final sentences = _splitIntoSentences(content);
          
          for (int i = 0; i < sentences.length; i++) {
            final subMsgId = '${msgId}_part$i';
            tempMessages.add({
              'sender': 'agent',
              'content': sentences[i],
              'timestamp': timestamp,
              'id': subMsgId,
            });
            
            _processedMessageIds.add(subMsgId);
          }
          
          _processedMessageIds.add(msgId);
        } else {
          tempMessages.add({
            'sender': sender,
            'content': content,
            'timestamp': timestamp,
            'id': msgId,
          });
          
          _processedMessageIds.add(msgId);
        }
      }
      
      tempMessages.sort((a, b) {
        String timeA = a['timestamp'] ?? '';
        String timeB = b['timestamp'] ?? '';
        if (timeA == timeB) {
          String idA = a['id'] ?? '';
          String idB = b['id'] ?? '';
          return idA.compareTo(idB);
        }
        return timeA.compareTo(timeB);
      });
      
      messages = tempMessages;
      
      if (messages.isNotEmpty) {
        String lastTime = messages.last['created_at'] ?? messages.last['timestamp'] ?? '';
        if (lastTime.compareTo(_lastPollTime) > 0) {
          _lastPollTime = lastTime;
        }
      }
    });
    
    _scrollToBottom();
  }

  void _scrollToBottom() {
    Future.delayed(const Duration(milliseconds: 100), () {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _sendMessage() async {
    final text = _controller.text.trim();
    if (text.isEmpty || _isLoading) return;

    setState(() {
      _isLoading = true;
      messages.add({
        'sender': 'user',
        'content': text,
        'timestamp': DateTime.now().toIso8601String(),
        'id': 'user_${DateTime.now().millisecondsSinceEpoch}',
      });
    });
    
    _controller.clear();
    _scrollToBottom();

    try {
      final response = await ApiService.sendMessage(text);
      final fullReply = response['reply'] ?? '我收到了你的信息。';
      final int aiDbId = response['ai_msg_id'] ?? 0;
      final sentences = _splitIntoSentences(fullReply);

      if (aiDbId > 0) {
        _processedMessageIds.add(aiDbId.toString());
        await _saveProcessedMessageIds();
      }

      for (int i = 0; i < sentences.length; i++) {
        final String subId = '${aiDbId}_part$i';
        
        _processedMessageIds.add(subId);
        
        if (i > 0) {
          await Future.delayed(const Duration(seconds: 3));
        }
        
        if (!mounted) return;

        setState(() {
          messages.add({
            'sender': 'agent',
            'content': sentences[i],
            'timestamp': DateTime.now().toIso8601String(),
            'id': subId,
          });
        });
        
        _scrollToBottom();
      }

      setState(() => _isLoading = false);
      
    } catch (e) {
      setState(() {
        _isLoading = false;
      });
      if (messages.isNotEmpty && messages.last['sender'] == 'user') {
        setState(() {
          messages.removeLast();
        });
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('发送失败: $e')),
      );
    }
  }

  List<String> _splitIntoSentences(String text) {
    if (text.isEmpty) return [];
    
    final sentences = <String>[];
    final lines = text.split('\n');
    
    for (int i = 0; i < lines.length; i++) {
      String trimmedLine = lines[i].trim();
      if (trimmedLine.isNotEmpty) {
        sentences.add(trimmedLine);
      }
    }
    
    if (sentences.isEmpty && text.trim().isNotEmpty) {
      sentences.add(text.trim());
    }
    
    return sentences;
  }

  void _showMenu(AppState appState) {
    showModalBottomSheet(
      context: context,
      builder: (context) => SafeArea(
        child: Wrap(
          children: [
            ListTile(
              leading: const Icon(Icons.edit),
              title: const Text('更改备注'),
              onTap: () {
                Navigator.pop(context);
                _editRemark(appState);
              },
            ),
            ListTile(
              leading: const Icon(Icons.face),
              title: const Text('更改他的头像'),
              onTap: () {
                Navigator.pop(context);
                _pickAvatar(appState, true);
              },
            ),
            ListTile(
              leading: const Icon(Icons.person_outline),
              title: const Text('更改自己头像'),
              onTap: () {
                Navigator.pop(context);
                _pickAvatar(appState, false);
              },
            ),
            ListTile(
              leading: const Icon(Icons.wallpaper),
              title: const Text('更改聊天背景'),
              onTap: () {
                Navigator.pop(context);
                _pickBackground(appState);
              },
            ),
          ],
        ),
      ),
    );
  }

  void _editRemark(AppState appState) {
    final c = TextEditingController(text: appState.luchenRemark);
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('修改备注'),
        content: TextField(controller: c),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('取消')),
          TextButton(onPressed: () {
            appState.updateLuchenRemark(c.text);
            Navigator.pop(context);
          }, child: const Text('确定')),
        ],
      ),
    );
  }

  Future<void> _pickAvatar(AppState appState, bool isLuchen) async {
    final XFile? img = await _picker.pickImage(source: ImageSource.gallery);
    if (img != null) {
      if (isLuchen) {
        appState.updateLuchenAvatar(img.path);
        ApiService.uploadLuchenAvatar(File(img.path));
      } else {
        appState.updateUserAvatar(img.path);
        ApiService.uploadUserAvatar(File(img.path));
      }
    }
  }

  Future<void> _pickBackground(AppState appState) async {
    final XFile? img = await _picker.pickImage(source: ImageSource.gallery);
    if (img != null) {
      appState.updateChatBackground(img.path);
    }
  }

  Widget _buildBubble(dynamic m, AppState appState) {
    bool isUser = m['sender'] == 'user';
    String avatar = isUser ? appState.userAvatar : appState.luchenAvatar;
    
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 5),
      child: Row(
        mainAxisAlignment: isUser ? MainAxisAlignment.end : MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (!isUser) _circleAvatar(avatar),
          const SizedBox(width: 8),
          Flexible(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.65),
              decoration: BoxDecoration(
                color: isUser 
                    ? const Color(0xFFF5E6E8) 
                    : Colors.white,
                borderRadius: BorderRadius.only(
                  topLeft: const Radius.circular(16),
                  topRight: const Radius.circular(16),
                  bottomLeft: Radius.circular(isUser ? 16 : 6),
                  bottomRight: Radius.circular(isUser ? 6 : 16),
                ),
                border: isUser ? null : Border.all(color: const Color(0xFFF0F0F0), width: 0.5),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.03),
                    blurRadius: 4,
                    offset: const Offset(0, 1),
                  ),
                ],
              ),
              child: Text(
                m['content'] ?? '',
                style: const TextStyle(
                  fontSize: 14,
                  color: Color(0xFF4A4A4A),
                  height: 1.5,
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          if (isUser) _circleAvatar(avatar),
        ],
      ),
    );
  }

  Widget _circleAvatar(String path) {
    return Container(
      width: 32,
      height: 32,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        border: Border.all(color: const Color(0xFFF0F0F0), width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.04),
            blurRadius: 3,
            offset: const Offset(0, 1),
          ),
        ],
      ),
      child: ClipOval(
        child: path.isNotEmpty 
            ? Image.file(File(path), fit: BoxFit.cover)
            : Container(
                color: const Color(0xFFF8F8F8),
                child: const Icon(Icons.person_outline_rounded, size: 18, color: Color(0xFFB0B0B0)),
              ),
      ),
    );
  }

  Widget _buildInputBar() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.95),
        border: Border(
          top: BorderSide(color: const Color(0xFFF0F0F0), width: 0.5),
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.02),
            blurRadius: 6,
            offset: const Offset(0, -1),
          ),
        ],
      ),
      child: SafeArea(
        child: Row(
          children: [
            Expanded(
              child: Container(
                decoration: BoxDecoration(
                  color: const Color(0xFFF8F8F8),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: const Color(0xFFF0F0F0), width: 0.5),
                ),
                padding: const EdgeInsets.only(left: 14, right: 6, top: 2, bottom: 2),
                child: TextField(
                  controller: _controller,
                  decoration: const InputDecoration(
                    hintText: '输入消息...',
                    hintStyle: TextStyle(color: Color(0xFFB0B0B0), fontSize: 13),
                    border: InputBorder.none,
                    contentPadding: EdgeInsets.symmetric(vertical: 8),
                  ),
                  style: const TextStyle(fontSize: 14, color: Color(0xFF4A4A4A)),
                  onSubmitted: (_) => _sendMessage(),
                ),
              ),
            ),
            const SizedBox(width: 6),
            Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [const Color(0xFFE8B4BC), const Color(0xFFD4A5AB)],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(
                    color: const Color(0xFFE8B4BC).withOpacity(0.3),
                    blurRadius: 4,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Material(
                color: Colors.transparent,
                child: InkWell(
                  onTap: _isLoading ? null : _sendMessage,
                  customBorder: const CircleBorder(),
                  child: Padding(
                    padding: const EdgeInsets.all(10),
                    child: _isLoading 
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                            ),
                          )
                        : const Icon(Icons.send_rounded, color: Colors.white, size: 18),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final appState = Provider.of<AppState>(context);
    return Scaffold(
      backgroundColor: const Color(0xFFFAFAFA),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: Text(
          appState.luchenRemark,
          style: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w500,
            color: Color(0xFF4A4A4A),
            letterSpacing: 0.5,
          ),
        ),
        iconTheme: const IconThemeData(color: Color(0xFF6B6B6B), size: 20),
        actions: [
          IconButton(
            icon: const Icon(Icons.more_horiz_rounded),
            onPressed: () => _showMenu(appState),
          ),
        ],
      ),
      body: Container(
        decoration: appState.chatBackgroundImage.isEmpty
            ? null
            : BoxDecoration(
                image: DecorationImage(
                  image: FileImage(File(appState.chatBackgroundImage)),
                  fit: BoxFit.cover,
                  colorFilter: ColorFilter.mode(
                    Colors.white.withOpacity(0.85),
                    BlendMode.lighten,
                  ),
                ),
              ),
        child: Column(
          children: [
            Expanded(
              child: ListView.builder(
                controller: _scrollController,
                padding: const EdgeInsets.only(top: 6, bottom: 6),
                itemCount: messages.length,
                itemBuilder: (context, index) {
                  final m = messages[index];
                  return _buildBubble(m, appState);
                },
              ),
            ),
            _buildInputBar(),
          ],
        ),
      ),
    );
  }
}
