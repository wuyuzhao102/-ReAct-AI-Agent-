package com.coursemate.archive.service.impl;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.coursemate.archive.dto.WrongQuestionCreateRequest;
import com.coursemate.archive.entity.Note;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.ArchiveQueryMapper;
import com.coursemate.archive.mapper.NoteMapper;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.archive.service.ArchiveService;
import com.coursemate.archive.vo.MessageVO;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.archive.vo.WrongQuestionVO;
import com.coursemate.chat.entity.Message;
import com.coursemate.chat.mapper.MessageMapper;
import com.coursemate.common.api.PageParam;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentTraceStep;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * 学习档案业务实现，所有查询与写操作均以当前登录用户为隔离条件。
 */
@Service
public class ArchiveServiceImpl implements ArchiveService {

    private static final Logger log = LoggerFactory.getLogger(ArchiveServiceImpl.class);
    private static final int MAX_KEYWORD_LENGTH = 100;
    private static final int MAX_QUESTION_LENGTH = 5000;
    private static final int MAX_ANSWER_LENGTH = 10000;
    private static final int MAX_ANALYSIS_LENGTH = 10000;
    private static final String NOTE_NOT_FOUND_MESSAGE = "笔记不存在或无权访问";
    private static final String SESSION_NOT_FOUND_MESSAGE = "会话不存在或无权访问";

    private final ArchiveQueryMapper archiveQueryMapper;
    private final NoteMapper noteMapper;
    private final WrongQuestionMapper wrongQuestionMapper;
    private final MessageMapper messageMapper;
    private final CoursewareMapper coursewareMapper;
    private final KnowledgeNodeMapper knowledgeNodeMapper;
    private final ObjectMapper objectMapper;

    public ArchiveServiceImpl(ArchiveQueryMapper archiveQueryMapper,
                              NoteMapper noteMapper,
                              WrongQuestionMapper wrongQuestionMapper,
                              MessageMapper messageMapper,
                              CoursewareMapper coursewareMapper,
                              KnowledgeNodeMapper knowledgeNodeMapper,
                              ObjectMapper objectMapper) {
        this.archiveQueryMapper = archiveQueryMapper;
        this.noteMapper = noteMapper;
        this.wrongQuestionMapper = wrongQuestionMapper;
        this.messageMapper = messageMapper;
        this.coursewareMapper = coursewareMapper;
        this.knowledgeNodeMapper = knowledgeNodeMapper;
        this.objectMapper = objectMapper;
    }

    @Override
    public PageResult<NoteVO> pageNotes(Long userId, Integer page, Integer size, Long coursewareId,
                                        String keyword, LocalDate startDate, LocalDate endDate) {
        requireUserId(userId);
        validateCoursewareId(coursewareId);
        PageParam pageParam = PageParam.normalize(page, size);
        DateRange range = dateRange(startDate, endDate);
        Page<NoteVO> result = archiveQueryMapper.selectNotePage(
                new Page<>(pageParam.page(), pageParam.size()),
                userId, coursewareId, normalizeKeyword(keyword), range.startTime(), range.endTime());
        result.getRecords().forEach(ArchiveServiceImpl::enrichNote);
        return new PageResult<>(result.getRecords(), result.getTotal(), pageParam.page(), pageParam.size());
    }

    @Override
    public NoteVO getNote(Long id, Long userId) {
        requireUserId(userId);
        if (id == null) {
            throw new BizException(ErrorCode.INVALID_PARAM, "笔记编号不合法");
        }
        NoteVO note = archiveQueryMapper.selectNoteDetail(id, userId);
        if (note == null) {
            throw new BizException(ErrorCode.NOT_FOUND, NOTE_NOT_FOUND_MESSAGE);
        }
        enrichNote(note);
        return note;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void deleteNote(Long id, Long userId) {
        requireUserId(userId);
        if (id == null) {
            throw new BizException(ErrorCode.INVALID_PARAM, "笔记编号不合法");
        }
        int deleted = noteMapper.delete(Wrappers.<Note>lambdaQuery()
                .eq(Note::getId, id)
                .eq(Note::getUserId, userId));
        if (deleted != 1) {
            throw new BizException(ErrorCode.NOT_FOUND, NOTE_NOT_FOUND_MESSAGE);
        }
    }

    @Override
    public PageResult<SessionVO> pageSessions(Long userId, Integer page, Integer size, Long coursewareId,
                                              String keyword, LocalDate startDate, LocalDate endDate) {
        requireUserId(userId);
        validateCoursewareId(coursewareId);
        PageParam pageParam = PageParam.normalize(page, size);
        DateRange range = dateRange(startDate, endDate);
        Page<SessionVO> result = archiveQueryMapper.selectSessionPage(
                new Page<>(pageParam.page(), pageParam.size()),
                userId, coursewareId, normalizeKeyword(keyword), range.startTime(), range.endTime());
        return new PageResult<>(result.getRecords(), result.getTotal(), pageParam.page(), pageParam.size());
    }

    @Override
    public SessionVO getSession(String id, Long userId) {
        requireUserId(userId);
        String key = id == null ? "" : id.trim();
        if (key.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, "会话编号不合法");
        }

        SessionVO session = archiveQueryMapper.selectSessionDetailBySessionId(key, userId);
        if (session == null && key.matches("\\d{1,18}")) {
            session = archiveQueryMapper.selectSessionDetailById(Long.valueOf(key), userId);
        }
        if (session == null) {
            throw new BizException(ErrorCode.NOT_FOUND, SESSION_NOT_FOUND_MESSAGE);
        }
        session.setMessages(loadMessages(session.getId()));
        return session;
    }

    @Override
    public PageResult<WrongQuestionVO> pageWrongQuestions(Long userId, Integer page, Integer size, Long coursewareId,
                                                           String keyword, LocalDate startDate, LocalDate endDate) {
        requireUserId(userId);
        validateCoursewareId(coursewareId);
        PageParam pageParam = PageParam.normalize(page, size);
        DateRange range = dateRange(startDate, endDate);
        Page<WrongQuestionVO> result = archiveQueryMapper.selectWrongQuestionPage(
                new Page<>(pageParam.page(), pageParam.size()),
                userId, coursewareId, normalizeKeyword(keyword), range.startTime(), range.endTime());
        return new PageResult<>(result.getRecords(), result.getTotal(), pageParam.page(), pageParam.size());
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public WrongQuestionVO createWrongQuestion(Long userId, WrongQuestionCreateRequest request) {
        requireUserId(userId);
        String question = normalizeRequired(request.question(), "请填写题目内容", MAX_QUESTION_LENGTH);
        String answer = normalizeOptional(request.answer(), MAX_ANSWER_LENGTH, "参考答案最多 10000 个字符");
        String analysis = normalizeOptional(request.analysis(), MAX_ANALYSIS_LENGTH, "解析最多 10000 个字符");
        Long coursewareId = request.coursewareId();
        validateCoursewareId(coursewareId);
        if (request.knowledgeNodeId() != null && request.knowledgeNodeId() <= 0) {
            throw new BizException(ErrorCode.INVALID_PARAM, "知识点编号不合法");
        }

        KnowledgeNode selectedNode = null;
        if (request.knowledgeNodeId() != null) {
            selectedNode = knowledgeNodeMapper.selectById(request.knowledgeNodeId());
            if (selectedNode == null) {
                throw new BizException(ErrorCode.NOT_FOUND, "知识点不存在或无权访问");
            }
            if (coursewareId != null && !Objects.equals(coursewareId, selectedNode.getCoursewareId())) {
                throw new BizException(ErrorCode.INVALID_PARAM, "知识点与课件不匹配");
            }
            coursewareId = selectedNode.getCoursewareId();
        }

        String coursewareName = null;
        List<KnowledgeNode> nodes = List.of();
        if (coursewareId != null) {
            Courseware courseware = coursewareMapper.selectById(coursewareId);
            if (courseware == null || !Objects.equals(courseware.getUserId(), userId)) {
                throw new BizException(ErrorCode.NOT_FOUND, "课件不存在或无权访问");
            }
            coursewareName = courseware.getFileName();
            nodes = knowledgeNodeMapper.selectByCoursewareId(coursewareId);
            if (selectedNode == null) {
                selectedNode = matchKnowledgeNode(question, nodes);
            }
        }

        WrongQuestion wrongQuestion = new WrongQuestion();
        wrongQuestion.setUserId(userId);
        wrongQuestion.setCoursewareId(coursewareId);
        wrongQuestion.setKnowledgeNodeId(selectedNode == null ? null : selectedNode.getId());
        wrongQuestion.setQuestion(question);
        wrongQuestion.setAnswer(answer);
        wrongQuestion.setAnalysis(analysis);
        wrongQuestion.setCreatedAt(LocalDateTime.now());
        wrongQuestionMapper.insert(wrongQuestion);

        if (selectedNode != null) {
            updateMasteryPath(selectedNode, nodes);
        }

        WrongQuestionVO vo = new WrongQuestionVO();
        vo.setId(wrongQuestion.getId());
        vo.setCoursewareId(wrongQuestion.getCoursewareId());
        vo.setCoursewareName(coursewareName);
        vo.setKnowledgeNodeId(wrongQuestion.getKnowledgeNodeId());
        vo.setKnowledgeNodeName(selectedNode == null ? null : selectedNode.getName());
        vo.setQuestion(question);
        vo.setAnswer(answer);
        vo.setAnalysis(analysis);
        vo.setCreatedAt(wrongQuestion.getCreatedAt());
        return vo;
    }

    /**
     * 错题优先匹配小节节点：先做标题去前缀后的完整包含匹配，再按二元片段重合度打分；
     * 都匹配不到时挂到根节点，确保统计仍能沿树向上汇总。
     */
    private static KnowledgeNode matchKnowledgeNode(String question, List<KnowledgeNode> nodes) {
        if (nodes == null || nodes.isEmpty()) {
            return null;
        }
        List<KnowledgeNode> sectionNodes = nodes.stream()
                .filter(node -> node.getParentId() != null)
                .toList();
        List<KnowledgeNode> candidates = sectionNodes.isEmpty() ? nodes : sectionNodes;
        String normalizedQuestion = normalizeMatchText(question);

        KnowledgeNode best = null;
        int bestScore = 0;
        int bestNameLength = 0;
        for (KnowledgeNode node : candidates) {
            String key = normalizeNodeKey(node.getName());
            if (key.length() < 2) {
                continue;
            }
            int score = matchScore(normalizedQuestion, key);
            if (score > 0 && (score > bestScore || (score == bestScore && key.length() > bestNameLength))) {
                best = node;
                bestScore = score;
                bestNameLength = key.length();
            }
        }
        if (best != null) {
            return best;
        }
        return nodes.stream()
                .filter(node -> node.getParentId() == null)
                .findFirst()
                .orElse(nodes.get(0));
    }

    private static int matchScore(String normalizedQuestion, String nodeKey) {
        if (normalizedQuestion.contains(nodeKey)) {
            return 1000 + nodeKey.length();
        }
        int hits = 0;
        for (int i = 0; i + 1 < nodeKey.length(); i++) {
            if (normalizedQuestion.contains(nodeKey.substring(i, i + 2))) {
                hits++;
            }
        }
        return hits > 0 ? hits * 10 + nodeKey.length() : 0;
    }

    private static String normalizeNodeKey(String name) {
        if (name == null) {
            return "";
        }
        String value = name.trim().toLowerCase(Locale.ROOT);
        value = value.replaceFirst("^第\\s*[一二三四五六七八九十百千0-9]+\\s*[章节部分讲]\\s*", "");
        value = value.replaceFirst("^\\d+(?:\\.\\d+)*\\s*", "");
        value = value.replaceFirst("^[一二三四五六七八九十百]+[、.．]\\s*", "");
        return normalizeMatchText(value);
    }

    private static String normalizeMatchText(String value) {
        if (value == null) {
            return "";
        }
        return value.toLowerCase(Locale.ROOT).replaceAll("[^\\p{L}\\p{N}]+", "");
    }

    private void updateMasteryPath(KnowledgeNode selectedNode, List<KnowledgeNode> nodes) {
        Map<Long, KnowledgeNode> nodeById = new LinkedHashMap<>();
        for (KnowledgeNode node : nodes) {
            if (node.getId() != null) {
                nodeById.put(node.getId(), node);
            }
        }
        if (selectedNode.getId() != null) {
            nodeById.put(selectedNode.getId(), selectedNode);
        }

        Set<Long> visited = new HashSet<>();
        KnowledgeNode current = selectedNode;
        while (current != null && current.getId() != null && visited.add(current.getId())) {
            current.setMasteryLevel(1);
            current.setAccuracy(BigDecimal.ZERO.setScale(2));
            knowledgeNodeMapper.updateById(current);
            current = current.getParentId() == null ? null : nodeById.get(current.getParentId());
        }
    }

    private List<MessageVO> loadMessages(Long conversationId) {
        List<Message> messages = messageMapper.selectList(Wrappers.<Message>lambdaQuery()
                .eq(Message::getConversationId, conversationId)
                .orderByAsc(Message::getCreatedAt)
                .orderByAsc(Message::getId));
        return messages.stream().map(this::toMessageVO).toList();
    }

    private MessageVO toMessageVO(Message message) {
        List<AgentTraceStep> trace = List.of();
        String traceJson = message.getTraceJson();
        if (traceJson != null && !traceJson.isBlank()) {
            try {
                List<AgentTraceStep> parsed = objectMapper.readValue(
                        traceJson, new TypeReference<List<AgentTraceStep>>() {
                        });
                trace = parsed == null ? List.of() : parsed;
            } catch (JsonProcessingException exception) {
                log.warn("解析消息 {} 的思考轨迹失败", message.getId());
            }
        }
        String answerSource = null;
        for (int i = trace.size() - 1; i >= 0; i--) {
            String source = trace.get(i).sourceType();
            if (source != null && !source.isBlank()) {
                answerSource = source;
                break;
            }
        }
        return new MessageVO(message.getId(), message.getRole(), message.getContent(), trace,
                message.getCreatedAt(), answerSource);
    }

    private static void enrichNote(NoteVO note) {
        if (note.getCoursewareName() != null && !note.getCoursewareName().isBlank()) {
            note.setSources(List.of(note.getCoursewareName()));
        } else {
            note.setSources(List.of());
        }
    }

    private static void requireUserId(Long userId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
    }

    private static void validateCoursewareId(Long coursewareId) {
        if (coursewareId != null && coursewareId <= 0) {
            throw new BizException(ErrorCode.INVALID_PARAM, "课件编号不合法");
        }
    }

    private static String normalizeKeyword(String keyword) {
        if (keyword == null) {
            return null;
        }
        String trimmed = keyword.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        if (trimmed.length() > MAX_KEYWORD_LENGTH) {
            throw new BizException(ErrorCode.INVALID_PARAM, "搜索关键词最多 100 个字符");
        }
        return trimmed;
    }

    private static String normalizeRequired(String value, String emptyMessage, int maxLength) {
        String trimmed = value == null ? "" : value.trim();
        if (trimmed.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, emptyMessage);
        }
        if (trimmed.length() > maxLength) {
            throw new BizException(ErrorCode.INVALID_PARAM, "题目内容最多 " + maxLength + " 个字符");
        }
        return trimmed;
    }

    private static String normalizeOptional(String value, int maxLength, String tooLongMessage) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        if (trimmed.length() > maxLength) {
            throw new BizException(ErrorCode.INVALID_PARAM, tooLongMessage);
        }
        return trimmed;
    }

    private static DateRange dateRange(LocalDate startDate, LocalDate endDate) {
        if (startDate != null && endDate != null && startDate.isAfter(endDate)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "开始日期不能晚于结束日期");
        }
        LocalDateTime startTime = startDate == null ? null : startDate.atStartOfDay();
        LocalDateTime endTime = endDate == null ? null : endDate.plusDays(1).atStartOfDay();
        return new DateRange(startTime, endTime);
    }

    private record DateRange(LocalDateTime startTime, LocalDateTime endTime) {
    }
}
