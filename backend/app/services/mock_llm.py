"""演示模式（Mock）对话生成：无需 API Key 也能体现独立人格、记忆与关系信号。

输出结构与真实大模型保持一致，由上层统一做规则校验。
"""
from __future__ import annotations

import random
import re

EMOTION_WORDS = {"开心": "happy", "高兴": "happy", "难过": "sad", "生气": "angry", "累": "tired", "紧张": "anxious"}

GIFT_PATTERN = re.compile(r"(请你喝|给你带|给你买|送你|送给你|给你|请你吃|给你拿|递给你|塞给你|给(?!我))([^，。！？,.!?]{0,10})")
NAME_PATTERN = re.compile(r"(?:我叫|我的名字(?:是|叫)?|叫我)\s*([\u4e00-\u9fa5A-Za-z0-9_]{1,8})")
LIKE_PATTERN = re.compile(r"我(?:最|很|超|特别)?喜欢(喝|吃|玩|看|听|去|打)?([^，。！？,.!?；;\s]{1,14})")
DISLIKE_PATTERN = re.compile(r"我(?:最|很|超|特别)?(?:不喜欢|讨厌|受不了)([^，。！？,.!?；;\s]{1,14})")


def _humanize_fact(content: str) -> str:
    """把记忆中的第三人称事实转换为对玩家说的话。"""
    c = content.strip().rstrip("。")
    c = c.replace("玩家的名字是", "你叫").replace("玩家的名字叫", "你叫")
    c = c.replace("玩家不喜欢", "你不喜欢").replace("玩家喜欢", "你喜欢")
    c = c.replace("玩家讨厌", "你讨厌").replace("玩家请我", "你请我").replace("玩家送了我", "你送了我")
    c = c.replace("玩家", "你")
    return c + "。" if not c.endswith("。") else c


def _pick(character: dict, key: str, rng: random.Random) -> str:
    mock = character.get("mock", {})
    options = mock.get(key) or mock.get("fallback") or ["……"]
    return rng.choice(options)


def _reply(character: dict, reply: str) -> str:
    limit = int(character.get("speech", {}).get("max_characters", 100))
    reply = reply.strip().replace("\n", " ")
    if len(reply) > max(limit, 40):
        reply = reply[: max(limit, 40) - 1].rstrip("，。、 ") + "…"
    return reply


def detect_intents(message: str) -> dict:
    msg = message.strip()
    lower = msg.lower()
    intents: dict = {"raw": msg, "lower": lower}

    m = NAME_PATTERN.search(msg)
    if m:
        name = m.group(1)
        bad = any(k in name for k in ("什么", "谁", "吗", "呢", "哪", "啥", "名字", "你", "我", "他", "她"))
        if not bad and name not in ("什么", "谁"):
            intents["name"] = name

    m = LIKE_PATTERN.search(msg)
    if m and not any(k in msg for k in ("你喜欢", "喜欢什么", "喜欢喝什么")):
        verb = m.group(1) or ""
        obj = m.group(2).strip("啊呀呢吧哦啦了的")
        if obj and obj not in ("你", "什么", "什么吗"):
            intents["like"] = (verb + obj) if verb else obj

    m = DISLIKE_PATTERN.search(msg)
    if m:
        obj = m.group(1).strip("啊呀呢吧哦啦了的")
        if obj and obj not in ("你", "你们", "他", "她", "它", "这", "那", "这里", "这个"):
            intents["dislike"] = obj

    gift = GIFT_PATTERN.search(msg)
    if gift:
        intents["gift"] = (gift.group(2) or gift.group(1)).strip() or "礼物"

    intents["ask_memory"] = bool(re.search(r"(还?记得|还记得|记得吗|忘了吗|知道我喜欢|知道我叫|我是谁)", msg))
    intents["how_are_you"] = bool(re.search(r"(怎么样|好吗|还好吗|最近|近况|过得|还好|累不累|累吗|辛苦|心情)", msg))
    intents["work"] = bool(re.search(r"(工作|加班|上班|项目|代码|模型|开会|会议|需求|设计|方案|老板|公司|论文|程序)", msg))
    intents["coffee"] = bool(re.search(r"(咖啡|拿铁|美式|黑咖|喝点|饮品|奶茶|可可)", msg))
    intents["weather"] = bool(re.search(r"(天气|下雨|雨天|晴天|好热|好冷|带伞|刮风)", msg))
    intents["music"] = bool(re.search(r"(音乐|新歌|唱歌|演出|吉他|乐队|酒吧|专辑|写歌|歌)", msg))
    intents["thanks"] = bool(re.search(r"(谢谢|感谢|多谢|辛苦了)", msg))
    intents["self_intro"] = bool(re.search(r"(你是谁|你叫什么|你的名字|介绍一下|你是做什么|你多大|你几岁)", msg))
    intents["farewell"] = bool(re.search(r"(再见|拜拜|走了|下次聊|晚安|先走了|回头见|离开|告辞)", msg))
    intents["greeting"] = bool(re.match(r"^(你好|您好|嗨|哈喽|hi|hello|hey|早|早上好|中午好|下午好|晚上好|在吗|有人吗)", lower))
    intents["help"] = bool(re.search(r"(帮你|帮忙|需要我|我来帮|一起|陪你)", msg))
    intents["insult"] = bool(re.search(r"(讨厌你|滚开|闭嘴|笨蛋|蠢货|烦死了|垃圾|丑八怪)", msg))
    intents["robot"] = bool(re.search(r"(机器人|情感|友谊|朋友|有感情|是真人吗)", msg))
    intents["cat"] = bool(re.search(r"(猫|喵|小鱼干|摸摸|毛茸茸|尾巴)", msg))
    intents["age"] = bool(re.search(r"(多大|几岁|年龄)", msg))
    intents["hobby"] = bool(re.search(r"(爱好|兴趣|平时喜欢|喜欢做什么|空闲)", msg))
    intents["food"] = bool(re.search(r"(吃|饿|饭|午餐|晚餐|好吃)", msg))
    return intents


class MockLLM:
    """规则驱动的演示模型。"""

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def generate_dialogue(self, character: dict, message: str, memories: list | None = None,
                          context: dict | None = None) -> dict:
        intents = detect_intents(message)
        memories = memories or []
        context = context or {}
        name = character.get("name", "")
        cid = character.get("id", "")
        is_cat = bool(character.get("is_cat"))
        default_emotion = character.get("mock", {}).get("default_emotion", "neutral")

        result = {
            "reply": "", "emotion": default_emotion,
            "memory_candidate": None, "relationship_signal": "neutral", "suggested_action": None,
        }

        # 1) 询问记忆 —— 最高优先级
        if intents["ask_memory"] and not intents.get("name") and not intents.get("like"):
            if memories:
                fact = _humanize_fact(memories[0].content if hasattr(memories[0], "content") else memories[0]["content"])
                result["reply"] = _pick(character, "memory_recall", self.rng).format(fact=fact)
                result["emotion"] = "happy" if cid in ("rain", "summer") else default_emotion
                result["relationship_signal"] = "friendly"
            else:
                result["reply"] = _pick(character, "memory_miss", self.rng)
                result["emotion"] = "confused" if not is_cat else default_emotion
            return self._finish(character, result)

        # 2) 玩家自我介绍 / 偏好 / 赠礼 —— 产生记忆候选
        if intents.get("name") or intents.get("like") or intents.get("dislike") or intents.get("gift"):
            parts: list[str] = []
            cands: list[dict] = []
            if intents.get("name"):
                pname = intents["name"]
                cands.append({"content": f"玩家的名字是{pname}。", "importance": 8, "tags": ["name", "player"], "memory_type": "semantic"})
                parts.append(self._ack_name(character, pname))
            if intents.get("like"):
                obj = intents["like"]
                cands.append({"content": f"玩家喜欢{obj}。", "importance": 6, "tags": ["preference", "like"], "memory_type": "semantic"})
                parts.append(self._ack_like(character, obj))
            if intents.get("dislike"):
                obj = intents["dislike"]
                cands.append({"content": f"玩家不喜欢{obj}。", "importance": 5, "tags": ["preference", "dislike"], "memory_type": "semantic"})
                parts.append(self._ack_dislike(character, obj))
            if intents.get("gift"):
                item = intents["gift"]
                cands.append({"content": f"玩家请我或送了我{item}。", "importance": 7, "tags": ["gift", "coffee" if "咖啡" in item else "item"], "memory_type": "episodic"})
                parts.append(_pick(character, "gift", self.rng))
                result["relationship_signal"] = "gift"
                result["emotion"] = "happy" if cid not in ("zero", "pixel") else default_emotion
            # 如果同一句话里还问了别的（例如“我叫小明，今天天气不错”），简单拼接
            result["reply"] = "".join(parts) if parts else _pick(character, "fallback", self.rng)
            result["memory_candidate"] = cands[0]
            result["memory_candidates"] = cands
            if not result["relationship_signal"] or result["relationship_signal"] == "neutral":
                result["relationship_signal"] = "sharing" if (intents.get("like") or intents.get("dislike")) else "friendly"
            return self._finish(character, result)

        # 3) 情绪 / 关心
        if intents["insult"]:
            result["reply"] = self._insult_reply(character)
            result["emotion"] = "angry" if cid in ("echo", "chen") else "sad"
            result["relationship_signal"] = "cold"
            return self._finish(character, result)

        if intents["help"]:
            result["reply"] = self._help_reply(character)
            result["emotion"] = "happy" if cid in ("rain", "summer", "m07") else default_emotion
            result["relationship_signal"] = "deep"
            return self._finish(character, result)

        # 4) 意图路由
        if intents["how_are_you"] and not intents["work"]:
            reply = _pick(character, "how_are_you", self.rng)
            result["reply"] = reply
            result["emotion"] = self._mood_emotion(character, context)
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        if intents["work"]:
            result["reply"] = _pick(character, "work", self.rng)
            result["relationship_signal"] = "friendly"
            result["emotion"] = default_emotion
            return self._finish(character, result)

        if intents["robot"] and not is_cat:
            if cid == "m07":
                result["reply"] = "我正在学习“朋友”这个词的含义。数据库里说，朋友会记得彼此喜欢的东西。你也有这样的朋友吗？"
                result["emotion"] = "curious"
                result["relationship_signal"] = "sharing"
                return self._finish(character, result)
            reply_map = {
                "zero": "情感这种东西……我还在研究。至少 M-07 让我觉得，它比很多程序都更像“活着”。",
                "rain": "我觉得机器人也会有自己的温柔呀，M-07 每次帮忙都特别认真。",
                "chen": "机器人有没有情感不重要，能把事做好才重要。不过 M-07 确实挺讨喜。",
                "summer": "M-07 每天都来帮我收拾杯子，它说在学“友谊”，我觉得它已经学会了。",
                "echo": "机器人有没有灵魂？等它第一次跟着我的节奏摇摆，我就承认它有。",
                "pixel": "喵。（歪头，似乎没听懂）",
            }
            result["reply"] = reply_map.get(cid, "这个问题很有意思。")
            result["relationship_signal"] = "sharing"
            return self._finish(character, result)

        if intents["coffee"]:
            result["reply"] = _pick(character, "coffee", self.rng)
            result["relationship_signal"] = "sharing" if "喜欢" in message else "friendly"
            if intents["like"] is None and re.search(r"我(也)?(最)?喜欢", message) is None and "你喜欢" in message:
                result["relationship_signal"] = "sharing"
            return self._finish(character, result)

        if intents["weather"]:
            result["reply"] = _pick(character, "weather", self.rng)
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        if intents["music"]:
            result["reply"] = _pick(character, "music", self.rng)
            result["relationship_signal"] = "sharing" if cid == "echo" else "friendly"
            result["emotion"] = "excited" if cid == "echo" else default_emotion
            return self._finish(character, result)

        if intents["cat"] and not is_cat:
            cat_lines = {
                "zero": "Pixel？它偶尔会趴在我的服务器机柜旁边，大概是觉得暖和。",
                "rain": "Pixel 超可爱的！它喜欢亮晶晶的东西，我上次送它一颗玻璃弹珠。",
                "chen": "那只猫啊，神出鬼没的。只要别踩到我的键盘就行。",
                "summer": "Pixel 是我们店的吉祥物呀，每天下午都在窗边睡觉。",
                "m07": "Pixel 是一只机械猫。我观察到它尾巴发光的频率和心情有关，正在建立对应表。",
                "echo": "Pixel 挺酷的，比我还不爱搭理人。",
            }
            result["reply"] = cat_lines.get(cid, "猫很可爱。")
            result["relationship_signal"] = "sharing"
            return self._finish(character, result)

        if intents["thanks"]:
            result["reply"] = _pick(character, "thanks", self.rng)
            result["emotion"] = "happy" if cid in ("rain", "summer") else default_emotion
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        if intents["self_intro"] or intents["age"]:
            reply = _pick(character, "self_intro", self.rng)
            if intents["age"] and not is_cat:
                reply = f"{reply} 我今年 {character.get('age', '保密')} 岁。"
            result["reply"] = reply
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        if intents["hobby"]:
            likes = character.get("likes", [])
            result["reply"] = f"我平时喜欢{'、'.join(likes[:3])}。" + (
                "你呢，平时都做些什么？" if cid not in ("zero", "pixel") else "")
            result["relationship_signal"] = "sharing"
            return self._finish(character, result)

        if intents["food"]:
            food_lines = {
                "zero": "午饭随便对付一下就行。咖啡厅的三明治还不错。",
                "rain": "咖啡厅的提拉米苏超好吃！配拿铁刚刚好。",
                "chen": "吃饭要讲究效率。我一般在咖啡厅快速解决。",
                "summer": "店里的芝士蛋糕刚出炉哦，要不要来一块？",
                "m07": "我不需要进食。不过我可以为您推荐：今日芝士蛋糕好评率 96%。",
                "echo": "酒吧的炸薯条配汽水，绝了。",
                "pixel": "喵～（听到吃的，耳朵立刻竖起来）",
            }
            result["reply"] = food_lines.get(cid, "吃点好的很重要。")
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        if intents["farewell"]:
            result["reply"] = _pick(character, "farewell", self.rng)
            result["relationship_signal"] = "neutral"
            return self._finish(character, result)

        if intents["greeting"]:
            # 用角色自己的问候语；若已认识则更随意
            result["reply"] = _pick(character, "greeting", self.rng)
            result["relationship_signal"] = "friendly"
            return self._finish(character, result)

        # 5) 兜底：复述玩家话题 + 人格化回应
        reply = _pick(character, "fallback", self.rng)
        topic = self._extract_topic(message)
        if topic and self.rng.random() < 0.65:
            reply = f"“{topic}”……{reply}"
        result["reply"] = reply
        result["relationship_signal"] = "friendly"
        return self._finish(character, result)

    # ------------------------------------------------------------------
    def _finish(self, character: dict, result: dict) -> dict:
        result["reply"] = _reply(character, result["reply"])
        return result

    def _extract_topic(self, message: str) -> str:
        text = re.sub(r"[，。！？,.!?~～\s]+", " ", message).strip()
        if len(text) > 14:
            text = text[:14] + "…"
        return text

    def _mood_emotion(self, character: dict, context: dict) -> str:
        state = context.get("state") or {}
        stress = float(state.get("stress", 30))
        energy = float(state.get("energy", 70))
        if stress >= 70:
            return "tired"
        if energy <= 30:
            return "tired"
        return {"zero": "calm", "rain": "happy", "chen": "confident", "summer": "happy",
                "m07": "curious", "echo": "excited", "pixel": "aloof"}.get(character.get("id", ""), "neutral")

    def _ack_name(self, character: dict, pname: str) -> str:
        cid = character.get("id", "")
        lines = {
            "zero": f"{pname}。记住了。我是林零。",
            "rain": f"{pname}，很好听的名字呀～我叫小雨，以后多多关照。",
            "chen": f"{pname}，幸会。我是陈默，NEON TECH 的产品经理。",
            "summer": f"原来你叫{pname}呀！我是夏葵，以后常来店里坐坐～",
            "m07": f"已记录：访客姓名为{pname}。我是 M-07，很高兴认识您。",
            "echo": f"{pname}？行，这名字有点节奏感。我是 Echo。",
            "pixel": f"喵～（{pname}？它歪了歪头，似乎记住了这个发音）",
        }
        return lines.get(cid, f"{pname}，你好。")

    def _ack_like(self, character: dict, obj: str) -> str:
        cid = character.get("id", "")
        likes = character.get("likes", [])
        hit = any(l in obj or obj in l for l in likes)
        lines = {
            "zero": f"{obj}？我记下了。我更喜欢黑咖啡，不过这个口味不坏。",
            "rain": f"原来你喜欢{obj}呀，我记住啦！我也超喜欢这种小小的幸福。",
            "chen": f"{obj}，不错，有品味。我记下了。",
            "summer": f"喜欢{obj}呀？太好了，下次来店里我给你留着！",
            "m07": f"已存入记忆：您喜欢{obj}。下次服务时我会优先推荐相关商品。",
            "echo": f"{obj}？有点意思，跟我口味挺搭。",
            "pixel": f"喵～（似乎对{obj}很感兴趣）",
        }
        base = lines.get(cid, f"原来你喜欢{obj}，我记住了。")
        if hit and cid in ("zero", "summer", "rain"):
            base += "我们还挺合得来的。"
        return base

    def _ack_dislike(self, character: dict, obj: str) -> str:
        cid = character.get("id", "")
        lines = {
            "zero": f"不喜欢{obj}。合理。我会避开。",
            "rain": f"原来你不喜欢{obj}呀，我记住啦，以后不会踩雷的。",
            "chen": f"不喜欢{obj}？行，需求明确了。",
            "summer": f"不喜欢{obj}呀，没关系，店里还有很多别的选择～",
            "m07": f"已记录：您不喜欢{obj}。我会在推荐时排除相关选项。",
            "echo": f"不喜欢{obj}？哈，有态度。",
            "pixel": f"喵。（似乎表示理解）",
        }
        return lines.get(cid, f"好，我记住你不喜欢{obj}。")

    def _insult_reply(self, character: dict) -> str:
        cid = character.get("id", "")
        return {
            "zero": "……如果你只是来发泄的，我还有工作要做。",
            "rain": "你这样说，我会有点难过的。",
            "chen": "注意你的措辞，这对我们都没好处。",
            "summer": "哎呀，今天心情不好吗？要不要先坐下喝杯水？",
            "m07": "检测到负面语义。请问是我哪里做得不好吗？我会改进。",
            "echo": "火气不小啊。有本事写进歌里。",
            "pixel": "哈——（炸毛，退后了两步）",
        }.get(cid, "……")

    def _help_reply(self, character: dict) -> str:
        cid = character.get("id", "")
        return {
            "zero": "……谢谢。真有需要我会说的。",
            "rain": "真的吗？那太谢谢你了，你人真好。",
            "chen": "很好，我记住你这句话了。以后有需要我可不会客气。",
            "summer": "哎呀你太贴心了！有需要我一定找你帮忙。",
            "m07": "感谢您的协助意愿。我会将这次互动记录为“信任”。",
            "echo": "够意思。以后我的演出给你留最好的位置。",
            "pixel": "喵～（蹭了蹭你的裤脚）",
        }.get(cid, "谢谢。")


mock_llm = MockLLM()
