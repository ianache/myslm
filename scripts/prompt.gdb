set pagination off
set confirm off
set disable-randomization off
set logging file /tmp/myllm-prompt-gdb.log
set logging overwrite on
set logging enabled on
break llama_chat_apply_template
commands
silent
printf "[PROMPT_BEGIN %ld]\n", $rdx
set $i=0
while $i < $rdx
printf "role=%s content=%s\n", *(char **)($rsi + $i*16), *(char **)($rsi + $i*16+8)
set $i=$i+1
end
printf "[PROMPT_END]\n"
continue
end
run --model /work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf < /tmp/myllm-prompt-input.txt
