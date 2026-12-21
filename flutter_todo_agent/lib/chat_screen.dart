import 'package:flutter/material.dart';
import 'api_service.dart';

class ChatMessageModel {
  final String text;
  final bool isUser;
  final bool isLoading;
  final bool isError;
  final bool needsConfirmation;

  ChatMessageModel({
    required this.text,
    required this.isUser,
    this.isLoading = false,
    this.isError = false,
    this.needsConfirmation = false,
  });
}

class ChatScreen extends StatefulWidget {
  /// Called when the agent created, updated or deleted a task.
  final VoidCallback? onTasksChanged;

  const ChatScreen({super.key, this.onTasksChanged});

  static const int maxHistoryTurns = 10;
  static const String confirmDeleteText = 'Yes, confirm the deletion';
  static const String cancelDeleteText = 'No, cancel the deletion';

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  static const _taskChangingTools = {'create_task', 'update_task', 'delete_task'};

  final List<ChatMessageModel> _messages = [
    ChatMessageModel(
      text: 'Welcome to Flutter TODO Agent! 🤖 How can I help you with your tasks today?',
      isUser: false,
    ),
  ];
  final _inputController = TextEditingController();
  bool _isSending = false;

  @override
  void dispose() {
    _inputController.dispose();
    super.dispose();
  }

  /// Previous conversation for the agent (without greeting/loading/errors).
  List<Map<String, String>> _buildHistory() {
    final turns = _messages
        .skip(1)
        .where((m) => !m.isLoading && !m.isError)
        .map((m) => {'role': m.isUser ? 'user' : 'agent', 'text': m.text})
        .toList();
    if (turns.length > ChatScreen.maxHistoryTurns) {
      return turns.sublist(turns.length - ChatScreen.maxHistoryTurns);
    }
    return turns;
  }

  Future<void> _sendMessage([String? override]) async {
    final text = (override ?? _inputController.text).trim();
    if (text.isEmpty || _isSending) return;

    final history = _buildHistory();

    _inputController.clear();
    setState(() {
      _messages.add(ChatMessageModel(text: text, isUser: true));
      _messages.add(ChatMessageModel(
        text: 'Thinking...',
        isUser: false,
        isLoading: true,
      ));
      _isSending = true;
    });

    final res = await ApiService.sendAgentMessage(text, history: history);
    if (!mounted) return;

    setState(() {
      _messages.removeWhere((msg) => msg.isLoading);
      _isSending = false;

      if (res != null && res.containsKey('response')) {
        _messages.add(ChatMessageModel(
          text: res['response'],
          isUser: false,
          needsConfirmation: res['needs_confirmation'] == true,
        ));
      } else {
        _messages.add(ChatMessageModel(
          text: ApiService.lastError ?? 'Could not reach the AI assistant.',
          isUser: false,
          isError: true,
        ));
      }
    });

    final tools = ((res?['tools_used'] ?? []) as List).cast<String>();
    if (tools.any(_taskChangingTools.contains)) {
      widget.onTasksChanged?.call();
    }
  }

  Widget _buildBubble(ChatMessageModel msg) {
    return Align(
      alignment: msg.isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 4),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        decoration: BoxDecoration(
          color: msg.isUser ? const Color(0xFF5520A8) : Colors.white,
          borderRadius: BorderRadius.circular(16),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.05),
              blurRadius: 4,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: msg.isLoading
            ? const Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  SizedBox(
                    width: 14,
                    height: 14,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  ),
                  SizedBox(width: 8),
                  Text('Thinking...'),
                ],
              )
            : Text(
                msg.text,
                style: TextStyle(
                  color: msg.isUser ? Colors.white : Colors.black87,
                  fontSize: 14,
                ),
              ),
      ),
    );
  }

  Widget _buildConfirmationButtons() {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          FilledButton(
            key: const Key('confirm_delete_button'),
            onPressed: () => _sendMessage(ChatScreen.confirmDeleteText),
            child: const Text('Confirm delete'),
          ),
          const SizedBox(width: 8),
          OutlinedButton(
            key: const Key('cancel_delete_button'),
            onPressed: () => _sendMessage(ChatScreen.cancelDeleteText),
            child: const Text('Cancel'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final last = _messages.last;
    final showConfirmation = last.needsConfirmation && !_isSending;

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.smart_toy, color: Colors.white),
            SizedBox(width: 8),
            Text('Flutter AI Agent'),
          ],
        ),
        backgroundColor: const Color(0xFF5520A8),
        foregroundColor: Colors.white,
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(12),
              children: [
                for (final msg in _messages) _buildBubble(msg),
                if (showConfirmation) _buildConfirmationButtons(),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.all(12),
            color: Colors.white,
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    key: const Key('chat_input'),
                    controller: _inputController,
                    onSubmitted: (_) => _sendMessage(),
                    decoration: InputDecoration(
                      hintText: 'Type a message...',
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(24),
                      ),
                      contentPadding:
                          const EdgeInsets.symmetric(horizontal: 16),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filled(
                  key: const Key('send_button'),
                  style: IconButton.styleFrom(
                    backgroundColor: const Color(0xFF5520A8),
                  ),
                  onPressed: _isSending ? null : () => _sendMessage(),
                  icon: const Icon(Icons.send, color: Colors.white),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
