import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\control\index.vue"
s = io.open(p, encoding="utf-8").read()
# 1) 加 computed import
s = s.replace("import { ref, onMounted } from 'vue'", "import { ref, computed, onMounted } from 'vue'")
# 2) 加过滤计算属性
s = s.replace("const chatUser = ref('')", "const chatUser = ref('')\nconst filteredChats = computed(() => chats.value.filter((c) => !chatUser.value || String(c.username || '').includes(chatUser.value)))")
# 3) 模板改用计算属性
s = s.replace("chats.filter((x:any) => !chatUser || String(x.username||'').includes(chatUser))", "filteredChats")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("computed filter fix")
