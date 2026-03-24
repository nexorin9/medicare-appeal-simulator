"""证据提取器 - 从电子病历中自动提取与拒付事项相关的证据记录。"""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from .rule_matcher import MatchResult


@dataclass
class EvidenceItem:
    """证据项数据模型。"""
    evidence_id: str
    category: str  # 证据分类：diagnosis, treatment, document, check, medication
    title: str  # 证据标题
    content: str  # 证据内容摘要
    timestamp: Optional[str] = None  # 时间戳
    department: Optional[str] = None  # 科室
    doctor: Optional[str] = None  # 医生
    related_rules: List[str] = None  # 相关拒付规则ID
    relevance_score: float = 0.0  # 相关性评分 (0-100)

    def __post_init__(self):
        if self.related_rules is None:
            self.related_rules = []

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "evidence_id": self.evidence_id,
            "category": self.category,
            "title": self.title,
            "content": self.content,
            "timestamp": self.timestamp,
            "department": self.department,
            "doctor": self.doctor,
            "related_rules": self.related_rules,
            "relevance_score": self.relevance_score,
        }


@dataclass
class EvidenceChain:
    """证据链数据模型。"""
    chain_id: str
    denial_rule_id: str
    denial_rule_name: str
    evidence_items: List[EvidenceItem]
    strength_score: float = 0.0  # 证据链强度 (0-100)
    gap_analysis: str = ""  # 证据缺口分析

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "chain_id": self.chain_id,
            "denial_rule_id": self.denial_rule_id,
            "denial_rule_name": self.denial_rule_name,
            "evidence_items": [e.to_dict() for e in self.evidence_items],
            "strength_score": self.strength_score,
            "gap_analysis": self.gap_analysis,
        }


class EvidenceExtractor:
    """证据提取器 - 从电子病历中提取与拒付事项相关的证据记录。"""

    # 证据分类关键词映射
    CATEGORY_KEYWORDS = {
        "diagnosis": ["诊断", "诊断明确", "诊断依据", "诊断结论", "诊断结果"],
        "treatment": ["治疗", "手术", "手术记录", "治疗记录", "处理", "干预", "手术经过"],
        "document": ["记录", "入院记录", "病程记录", "手术记录", "麻醉记录", "讨论记录", "告知", "同意书"],
        "check": ["检查", "检验", "result", "检查结果", "化验", "影像", "实验室"],
        "medication": ["用药", "药物", "处方", "医嘱", "剂量", "服药", "注射"],
        "nursing": ["护理", "护理记录", "生命体征", "体温", "血压", "心率"],
        "consent": ["知情", "同意", "签字", "告知", "签名"],
    }

    # 日期时间正则表达式
    DATE_PATTERN = re.compile(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,3,4}日?)')
    TIME_PATTERN = re.compile(r'(\d{1,2}[:时]\d{1,2}[:分]?\d{0,2}?)')

    def __init__(self):
        """初始化证据提取器。"""
        self._extracted_evidence: List[EvidenceItem] = None
        self._evidence_index: Dict[str, List[EvidenceItem]] = {}
        self._processed_records: List[str] = []

    def extract_from_text(self, medical_text: str, rules: Optional[List] = None) -> List[EvidenceItem]:
        """从电子病历文本中提取证据。

        Args:
            medical_text: 电子病历文本
            rules: 相关拒付规则列表，用于定向提取证据

        Returns:
            EvidenceItem 列表
        """
        self._extracted_evidence = []
        self._evidence_index = {}

        # 如果提供了规则，根据规则关键词定向提取
        if rules:
            for rule in rules:
                self._extract_evidence_by_rule(medical_text, rule)
        else:
            # 默认分类提取
            self._extract_all_categories(medical_text)

        return self._extracted_evidence

    def _extract_evidence_by_rule(self, medical_text: str, rule) -> None:
        """根据拒付规则定向提取证据。

        Args:
            medical_text: 电子病历文本
            rule: 拒付规则对象
        """
        rule_id = getattr(rule, 'rule_id', rule.get('rule_id', 'UNKNOWN'))
        keywords = getattr(rule, 'keywords', rule.get('keywords', []))
        evidence_types = getattr(rule, 'evidence_types', rule.get('required_materials', []))

        for keyword in keywords:
            # 查找包含关键词的段落
            sentences = self._split_into_sentences(medical_text)
            for sentence in sentences:
                if keyword in sentence or keyword.lower() in sentence.lower():
                    # 提取证据段落上下文
                    evidence_text = self._extract_context(sentence, medical_text, context_chars=200)

                    # 分类证据
                    category = self._categorize_evidence(evidence_text)

                    # 提取时间信息
                    timestamp = self._extract_timestamp(sentence)

                    # 提取医生信息
                    doctor = self._extract_doctor(sentence)

                    evidence = EvidenceItem(
                        evidence_id=f"EVD-{rule_id}-{len(self._extracted_evidence):03d}",
                        category=category,
                        title=f"{keyword}记录",
                        content=evidence_text,
                        timestamp=timestamp,
                        doctor=doctor,
                        related_rules=[rule_id],
                        relevance_score=80.0,
                    )
                    self._add_evidence(evidence)

    def _extract_all_categories(self, medical_text: str) -> None:
        """提取所有类别的证据。

        Args:
            medical_text: 电子病历文本
        """
        sentences = self._split_into_sentences(medical_text)

        for i, sentence in enumerate(sentences):
            # 检查句子属于哪个类别
            for category, keywords in self.CATEGORY_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in sentence or keyword.lower() in sentence.lower():
                        # 获取完整上下文
                        evidence_text = self._extract_context(sentence, medical_text, context_chars=300)

                        # 提取元信息
                        timestamp = self._extract_timestamp(sentence)
                        department = self._extract_department(sentence)
                        doctor = self._extract_doctor(sentence)

                        # 生成证据ID
                        evidence_id = f"EVD-{category}-{len(self._extracted_evidence):03d}"

                        evidence = EvidenceItem(
                            evidence_id=evidence_id,
                            category=category,
                            title=self._generate_evidence_title(category, sentence),
                            content=evidence_text,
                            timestamp=timestamp,
                            department=department,
                            doctor=doctor,
                            related_rules=[],
                            relevance_score=60.0,
                        )
                        self._add_evidence(evidence)
                        break

    def _split_into_sentences(self, text: str) -> List[str]:
        """将文本分割为句子。

        Args:
            text: 原始文本

        Returns:
            句子列表
        """
        # 按换行和标点分割
        sentences = re.split(r'[。！？\n]+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 6]

    def _extract_context(self, key_sentence: str, full_text: str, context_chars: int = 100) -> str:
        """提取关键词所在的上下文。

        Args:
            key_sentence: 包含关键词的句子
            full_text: 完整文本
            context_chars: 上下文字符数

        Returns:
            上下文文本
        """
        # 在完整文本中找到句子位置
        idx = full_text.find(key_sentence)
        if idx < 0:
            return key_sentence

        # 提取上下文
        start = max(0, idx - context_chars)
        end = min(len(full_text), idx + len(key_sentence) + context_chars)

        context = full_text[start:end].strip()

        # 清理多余空白
        context = re.sub(r'\s+', ' ', context)

        return context

    def _categorize_evidence(self, text: str) -> str:
        """对证据进行分类。

        Args:
            text: 证据文本

        Returns:
            证据类别
        """
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text or keyword.lower() in text.lower():
                    return category
        return "general"

    def _extract_timestamp(self, text: str) -> Optional[str]:
        """从文本中提取时间戳。

        Args:
            text: 输入文本

        Returns:
            提取的时间字符串，格式为 YYYY-MM-DD
        """
        # 查找日期
        date_match = re.search(r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})日?', text)
        if date_match:
            year = date_match.group(1)
            month = date_match.group(2).zfill(2)
            day = date_match.group(3).zfill(2)
            return f"{year}-{month}-{day}"

        return None

    def _extract_doctor(self, text: str) -> Optional[str]:
        """从文本中提取医生姓名。

        Args:
            text: 输入文本

        Returns:
            医生姓名
        """
        # 常见中文姓氏
        surnames = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张"

        # 匹配"手术者：张医生"或"主刀：李医生"格式
        pattern1 = rf'(?:手术者|主刀|医师|主治)[:：]\s*([{surnames}]{{1,2}}医生)'
        match = re.search(pattern1, text)
        if match:
            return match.group(1).strip()

        # 匹配"张医生"格式
        pattern2 = rf'([{surnames}]{{1,2}}医生)'
        match = re.search(pattern2, text)
        if match:
            return match.group(1).strip()

        return None

    def _extract_department(self, text: str) -> Optional[str]:
        """从文本中提取科室。

        Args:
            text: 输入文本

        Returns:
            科室名称
        """
        dept_patterns = [
            r'(?:科室|科)[:：]\s*([内外妇儿神精心脑血消化呼循神精核医学]|[内外妇儿]{1,2}科|[内外]{1,2}[科学]{1,2}院|[内外]{1,2}][科学]{1,2}室|[内外]{1,2}科诊室)',
            r'(急诊|ICU|重症|手术室|放射|影像|检验|病理科|药剂科|超声|心电|内镜|病理|麻醉)',
        ]

        for pattern in dept_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()

        return None

    def _generate_evidence_title(self, category: str, snippet: str) -> str:
        """根据证据类别和内容生成标题。

        Args:
            category: 证据类别
            snippet: 内容片段

        Returns:
            证据标题
        """
        titles = {
            "diagnosis": "诊断记录",
            "treatment": "治疗记录",
            "document": "病历记录",
            "check": "检查结果",
            "medication": "用药记录",
            "nursing": "护理记录",
            "consent": "知情同意",
            "general": "医疗证据",
        }
        return titles.get(category, "医疗证据")

    def _add_evidence(self, evidence: EvidenceItem) -> None:
        """添加证据到列表和索引。

        Args:
            evidence: EvidenceItem 对象
        """
        if evidence not in self._extracted_evidence:
            self._extracted_evidence.append(evidence)

            # 按类别索引
            if evidence.category not in self._evidence_index:
                self._evidence_index[evidence.category] = []
            self._evidence_index[evidence.category].append(evidence)

    def get_evidence_by_category(self, category: str) -> List[EvidenceItem]:
        """按类别获取证据。

        Args:
            category: 证据类别

        Returns:
            EvidenceItem 列表
        """
        return self._evidence_index.get(category, [])

    def get_all_evidence(self) -> List[EvidenceItem]:
        """获取所有已提取的证据。

        Returns:
            EvidenceItem 列表
        """
        return self._extracted_evidence or []

    def get_evidence_by_rule(self, rule_id: str) -> List[EvidenceItem]:
        """获取与特定规则相关的证据。

        Args:
            rule_id: 拒付规则ID

        Returns:
            EvidenceItem 列表
        """
        if not self._extracted_evidence:
            return []

        return [
            e for e in self._extracted_evidence
            if rule_id in e.related_rules
        ]

    def clear(self) -> None:
        """清空已提取的证据。"""
        self._extracted_evidence = []
        self._evidence_index = {}
        self._processed_records = []


class EvidenceChainBuilder:
    """证据链构建器 - 为每个拒付规则构建证据链。"""

    def __init__(self):
        """初始化证据链构建器。"""
        self._chains: List[EvidenceChain] = []

    def build_chain(self, rule_id: str, rule_name: str, evidence_items: List[EvidenceItem]) -> EvidenceChain:
        """为给定规则构建证据链。

        Args:
            rule_id: 拒付规则ID
            rule_name: 拒付规则名称
            evidence_items: 相关证据项列表

        Returns:
            EvidenceChain 对象
        """
        # 计算证据链强度
        strength_score = self._calculate_chain_strength(evidence_items)

        # 分析证据缺口
        gap_analysis = self._analyze_evidence_gaps(evidence_items, rule_name)

        chain = EvidenceChain(
            chain_id=f"CHAIN-{rule_id}",
            denial_rule_id=rule_id,
            denial_rule_name=rule_name,
            evidence_items=evidence_items,
            strength_score=strength_score,
            gap_analysis=gap_analysis,
        )

        self._chains.append(chain)
        return chain

    def _calculate_chain_strength(self, evidence_items: List[EvidenceItem]) -> float:
        """计算证据链强度。

        Args:
            evidence_items: 证据项列表

        Returns:
            强度评分 (0-100)
        """
        if not evidence_items:
            return 0.0

        # 基础分：有证据则50分
        base_score = 50.0

        # 评分调整
        # 1. 证据数量加成（最多+20分）
        num_score = min(len(evidence_items) * 5, 20)

        # 2. 相关性平均分加成（最多+30分）
        avg_relevance = sum(e.relevance_score for e in evidence_items) / len(evidence_items)
        relevance_score = avg_relevance * 0.3

        return min(base_score + num_score + relevance_score, 100.0)

    def _analyze_evidence_gaps(self, evidence_items: List[EvidenceItem], rule_name: str) -> str:
        """分析证据缺口。

        Args:
            evidence_items: 证据项列表
            rule_name: 规则名称

        Returns:
            证据缺口分析文本
        """
        if not evidence_items:
            return f"未找到相关证据，建议补充与'{rule_name}'相关的医疗记录。"

        # 分析证据覆盖情况
        categories_filled = set(e.category for e in evidence_items)

        # 常见关键证据类别
        key_categories = {"diagnosis", "treatment", "document", "consent"}

        missing_categories = key_categories - categories_filled

        if not missing_categories:
            return "现有证据较为完整，涵盖了诊断、治疗、记录和知情同意等关键环节。"

        missing_names = {"诊断": "diagnosis", "治疗": "treatment", "记录": "document", "知情同意": "consent"}
        missing_list = [name for name, cat in missing_names.items() if cat in missing_categories]

        return f"证据存在缺口：缺少{'、'.join(missing_list)}等相关记录。建议补充这些材料以增强证据链。"

    def get_all_chains(self) -> List[EvidenceChain]:
        """获取所有证据链。

        Returns:
            EvidenceChain 列表
        """
        return self._chains

    def get_chain_by_rule(self, rule_id: str) -> Optional[EvidenceChain]:
        """根据规则ID获取证据链。

        Args:
            rule_id: 拒付规则ID

        Returns:
            EvidenceChain 对象或 None
        """
        for chain in self._chains:
            if chain.denial_rule_id == rule_id:
                return chain
        return None

    def clear(self) -> None:
        """清空所有证据链。"""
        self._chains = []


# 全局默认提取器实例
_default_extractor: Optional[EvidenceExtractor] = None
_default_chain_builder: Optional[EvidenceChainBuilder] = None


def get_extractor() -> EvidenceExtractor:
    """获取全局默认证据提取器。

    Returns:
        EvidenceExtractor 实例
    """
    global _default_extractor
    if _default_extractor is None:
        _default_extractor = EvidenceExtractor()
    return _default_extractor


def build_evidence_chain(rule_id: str, rule_name: str, evidence_items: List[EvidenceItem]) -> EvidenceChain:
    """便捷函数：构建证据链。

    Args:
        rule_id: 拒付规则ID
        rule_name: 拒付规则名称
        evidence_items: 相关证据项

    Returns:
        EvidenceChain 对象
    """
    builder = EvidenceChainBuilder()
    return builder.build_chain(rule_id, rule_name, evidence_items)


def extract_evidence_from_text(medical_text: str) -> List[EvidenceItem]:
    """便捷函数：从文本提取证据。

    Args:
        medical_text: 电子病历文本

    Returns:
        EvidenceItem 列表
    """
    extractor = get_extractor()
    return extractor.extract_from_text(medical_text)
