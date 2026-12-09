import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\control\index.vue"
s = io.open(p, encoding="utf-8").read()
# 找到错插的面板块
start = s.index("    <div class=\"panel-card\">\n      <div class=\"panel-title\">云端聊天记录")
end = s.index("    </div>\n    </div>\n  </div>\n</template>", start) + len("    </div>\n")
block = s[start:end]
s = s[:start] + s[end:]
# 现在结构应该是 ... 主动私信按钮 </div>(row) </div>(panel-card) </div>(grid) </template>
# 找到 grid 的闭合：最后一个 "  </div>\n</template>" 前的 "    </div>\n"
close = s.index("  </div>\n</template>")
# 在 grid 闭合前插入面板
s = s[:close] + block + "\n" + s[close:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("panel moved")
