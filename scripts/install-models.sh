#!/bin/zsh
# Install the three models Engram needs, once, with SHA-256 checks.
#
#   zsh install-models.sh
#
# For people using the released app, who have no Python set up. It does
# what ai-engine/scripts/fetch_models.py does (the same files, revisions and
# hashes; a test keeps the two in step): it downloads from Hugging Face with
# curl into ~/Library/Application Support/dev.engram.app/models and checks
# every file. About 2.7 GB. This is the only step that uses the network;
# Engram itself never does.
set -euo pipefail

DEST="${ENGRAM_MODEL_DIR:-$HOME/Library/Application Support/dev.engram.app/models}"
mkdir -p "$DEST"
echo "Models directory: $DEST"

# repo revision folder file sha256
MODELS=(
  "unsloth/Qwen3-4B-Instruct-2507-GGUF a06e946bb6b655725eafa393f4a9745d460374c9 . Qwen3-4B-Instruct-2507-Q4_K_M.gguf 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 1_Pooling/config.json 4be450dde3b0273bb9787637cfbd28fe04a7ba6ab9d36ac48e92b11e350ffc23"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 config.json 953f9c0d463486b10a6871cc2fd59f223b2c70184f49815e7efbcab5d8908b41"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 config_sentence_transformers.json 061ca9d39661d6c6d6de5ba27f79a1cd5770ea247f8d46412a68a498dc5ac9f3"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 model.safetensors 53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 modules.json 84e40c8e006c9b1d6c122e02cba9b02458120b5fb0c87b746c41e0207cf642cf"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 sentence_bert_config.json fc1993fde0a95c24ec6c022539d41cf6e2f7c9721e5415d6fb6897472a9cd4b7"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 special_tokens_map.json 303df45a03609e4ead04bc3dc1536d0ab19b5358db685b6f3da123d05ec200e3"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 tokenizer.json be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 tokenizer_config.json acb92769e8195aabd29b7b2137a9e6d6e25c476a4f15aa4355c233426c61576b"
  "sentence-transformers/all-MiniLM-L6-v2 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 all-MiniLM-L6-v2 vocab.txt 07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"
  "Systran/faster-whisper-base.en 3d3d5dee26484f91867d81cb899cfcf72b96be6c faster-whisper-base.en config.json f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb"
  "Systran/faster-whisper-base.en 3d3d5dee26484f91867d81cb899cfcf72b96be6c faster-whisper-base.en model.bin 2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef"
  "Systran/faster-whisper-base.en 3d3d5dee26484f91867d81cb899cfcf72b96be6c faster-whisper-base.en tokenizer.json 929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df"
  "Systran/faster-whisper-base.en 3d3d5dee26484f91867d81cb899cfcf72b96be6c faster-whisper-base.en vocabulary.txt ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf"
)
EMPTY_DIRS=("all-MiniLM-L6-v2/2_Normalize")

failed=0
for entry in "${MODELS[@]}"; do
  read -r repo rev dir file sum <<< "$entry"
  target="$DEST/$dir/$file"
  mkdir -p "$(dirname "$target")"
  if [[ -f "$target" ]] && [[ "$(shasum -a 256 "$target" | cut -d' ' -f1)" == "$sum" ]]; then
    echo "  ok        $dir/$file"
    continue
  fi
  echo "  fetching  $dir/$file"
  curl -fL --retry 3 --progress-bar -o "$target.part" "https://huggingface.co/$repo/resolve/$rev/$file"
  if [[ "$(shasum -a 256 "$target.part" | cut -d' ' -f1)" == "$sum" ]]; then
    mv "$target.part" "$target"
    echo "  verified  $dir/$file"
  else
    rm -f "$target.part"
    echo "  FAILED    $dir/$file: checksum does not match"
    failed=1
  fi
done
for d in "${EMPTY_DIRS[@]}"; do mkdir -p "$DEST/$d"; done

if [[ $failed -ne 0 ]]; then
  echo "Some files failed. Run the script again."
  exit 1
fi
echo "All models installed and verified. Start Engram."
