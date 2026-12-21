import 'package:flutter/material.dart';
import 'api_service.dart';

class TasksScreen extends StatefulWidget {
  final Future<void> Function()? onLogout;

  const TasksScreen({super.key, this.onLogout});

  @override
  State<TasksScreen> createState() => _TasksScreenState();
}

class _TasksScreenState extends State<TasksScreen> {
  List<dynamic> _tasks = [];
  bool _isLoading = true;
  String _search = '';
  String _status = 'All';

  @override
  void initState() {
    super.initState();
    _load();
  }

  List<dynamic> get _visibleTasks {
    return _tasks.where((raw) {
      final task = raw as Map<String, dynamic>;
      final title = (task['title'] ?? '').toString().toLowerCase();
      final matchesSearch = title.contains(_search.toLowerCase());
      final done = task['is_completed'] == true;
      final matchesStatus = _status == 'All' ||
          (_status == 'Completed' && done) ||
          (_status == 'Pending' && !done);
      return matchesSearch && matchesStatus;
    }).toList();
  }

  Future<void> _load() async {
    setState(() => _isLoading = true);
    final tasks = await ApiService.getTasks();
    if (!mounted) return;
    setState(() {
      _tasks = tasks;
      _isLoading = false;
    });
    if (ApiService.lastError != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ApiService.lastError!)),
      );
    }
  }

  Future<void> _toggle(Map<String, dynamic> task, bool completed) async {
    final ok = await ApiService.setTaskCompleted(task['id'] as int, completed);
    if (!mounted) return;
    if (ok) {
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ApiService.lastError ?? 'Could not update the task')),
      );
    }
  }

  Future<void> _delete(Map<String, dynamic> task) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete task'),
        content: Text('Delete "${task['title']}"?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    final ok = await ApiService.deleteTask(task['id'] as int);
    if (!mounted) return;
    if (ok) {
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ApiService.lastError ?? 'Could not delete the task')),
      );
    }
  }

  Future<void> _showAddTaskDialog({Map<String, dynamic>? existing}) async {
    final isEditing = existing != null;
    // Not disposed by hand: the dialog still uses them while it animates out.
    final titleController = TextEditingController(
      text: existing?['title']?.toString() ?? '',
    );
    final descriptionController = TextEditingController(
      text: existing?['description']?.toString() ?? '',
    );
    String priority = existing?['priority']?.toString() ?? 'Medium';
    String category = existing?['category']?.toString() ?? 'Personal';
    String? titleError;
    final initialDueDate = existing?['due_date'];
    DateTime? dueDate = initialDueDate is int
        ? DateTime.fromMillisecondsSinceEpoch(initialDueDate)
        : null;

    final saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: Text(isEditing ? 'Edit task' : 'Add a task'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: titleController,
                  autofocus: true,
                  decoration: InputDecoration(
                    labelText: 'Title',
                    errorText: titleError,
                  ),
                ),
                TextField(
                  controller: descriptionController,
                  decoration: const InputDecoration(labelText: 'Description (optional)'),
                  maxLines: 2,
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: priority,
                  decoration: const InputDecoration(labelText: 'Priority'),
                  items: const ['Low', 'Medium', 'High']
                      .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                      .toList(),
                  onChanged: (v) => setDialogState(() => priority = v ?? 'Medium'),
                ),
                DropdownButtonFormField<String>(
                  initialValue: category,
                  decoration: const InputDecoration(labelText: 'Category'),
                  // A task may hold a category from another client; without it
                  // in the list the dropdown crashes.
                  items: {'Personal', 'Work', 'Study', 'Health', 'Other', category}
                      .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                      .toList(),
                  onChanged: (v) => setDialogState(() => category = v ?? 'Personal'),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        dueDate == null
                            ? 'No due date'
                            : 'Due: ${dueDate!.year}/${dueDate!.month}/${dueDate!.day}',
                      ),
                    ),
                    TextButton(
                      onPressed: () async {
                        final selected = await showDatePicker(
                          context: dialogContext,
                          initialDate: dueDate ?? DateTime.now(),
                          firstDate: DateTime(2020),
                          lastDate: DateTime(2100),
                        );
                        if (selected != null) {
                          setDialogState(() => dueDate = selected);
                        }
                      },
                      child: const Text('Pick a date'),
                    ),
                    if (dueDate != null)
                      IconButton(
                        tooltip: 'Clear due date',
                        onPressed: () => setDialogState(() => dueDate = null),
                        icon: const Icon(Icons.clear),
                      ),
                  ],
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (titleController.text.trim().isEmpty) {
                  setDialogState(() => titleError = 'A title is required');
                } else {
                  Navigator.pop(dialogContext, true);
                }
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );

    if (saved == true) {
      final dueDateMillis = dueDate?.millisecondsSinceEpoch;
      final ok = isEditing
          ? await ApiService.updateTask(
              existing['id'] as int,
              title: titleController.text,
              description: descriptionController.text,
              priority: priority,
              category: category,
              dueDate: dueDateMillis,
            )
          : await ApiService.createTask(
              title: titleController.text,
              description: descriptionController.text,
              priority: priority,
              category: category,
              dueDate: dueDateMillis,
            );
      if (!mounted) return;
      if (ok) {
        await _load();
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(ApiService.lastError ?? 'Could not save the task')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final visible = _visibleTasks;
    return Scaffold(
      appBar: AppBar(
        title: const Text('My Tasks'),
        backgroundColor: const Color(0xFF5520A8),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            tooltip: 'Log out',
            onPressed: widget.onLogout,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _showAddTaskDialog,
        backgroundColor: const Color(0xFF5520A8),
        foregroundColor: Colors.white,
        child: const Icon(Icons.add),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: TextField(
              onChanged: (v) => setState(() => _search = v.trim()),
              decoration: const InputDecoration(
                hintText: 'Search tasks...',
                prefixIcon: Icon(Icons.search),
                border: OutlineInputBorder(),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            child: DropdownButtonFormField<String>(
              initialValue: _status,
              decoration: const InputDecoration(
                labelText: 'Status',
                border: OutlineInputBorder(),
                isDense: true,
              ),
              items: const ['All', 'Pending', 'Completed']
                  .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                  .toList(),
              onChanged: (v) => setState(() => _status = v ?? 'All'),
            ),
          ),
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator())
                : RefreshIndicator(
                    onRefresh: _load,
                    child: visible.isEmpty
                        ? ListView(
                            children: const [
                              SizedBox(height: 100),
                              Center(child: Text('No matching tasks')),
                            ],
                          )
                        : ListView.builder(
                            itemCount: visible.length,
                            itemBuilder: (context, index) {
                              final task = visible[index] as Map<String, dynamic>;
                              final done = task['is_completed'] == true;
                              final dueDate = task['due_date'];
                              // Local time as "2030-05-01 17:00".
                              final due = dueDate is int
                                  ? ' • Due ${DateTime.fromMillisecondsSinceEpoch(dueDate).toString().substring(0, 16)}'
                                  : '';
                              return CheckboxListTile(
                                key: Key('task_${task['id']}'),
                                value: done,
                                onChanged: (v) => _toggle(task, v ?? false),
                                title: Text(
                                  task['title'] ?? '',
                                  style: TextStyle(
                                    decoration: done
                                        ? TextDecoration.lineThrough
                                        : null,
                                  ),
                                ),
                                subtitle: Text(
                                  '${task['priority'] ?? 'Medium'} • ${task['category'] ?? 'Personal'}$due',
                                ),
                                secondary: PopupMenuButton<String>(
                                  onSelected: (action) {
                                    if (action == 'edit') {
                                      _showAddTaskDialog(existing: task);
                                    } else if (action == 'delete') {
                                      _delete(task);
                                    }
                                  },
                                  itemBuilder: (context) => const [
                                    PopupMenuItem(
                                      value: 'edit',
                                      child: Text('Edit'),
                                    ),
                                    PopupMenuItem(
                                      value: 'delete',
                                      child: Text('Delete'),
                                    ),
                                  ],
                                ),
                              );
                            },
                          ),
                  ),
          ),
        ],
      ),
    );
  }
}
