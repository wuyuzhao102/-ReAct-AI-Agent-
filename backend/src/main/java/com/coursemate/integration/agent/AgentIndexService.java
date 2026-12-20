package com.coursemate.integration.agent;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.entity.CoursewareText;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.mapper.CoursewareTextMapper;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 为智能体提供只读索引快照：只返回指定用户已解析成功的课件及其段落。
 */
@Service
public class AgentIndexService {

    private final CoursewareMapper coursewareMapper;
    private final CoursewareTextMapper coursewareTextMapper;

    public AgentIndexService(CoursewareMapper coursewareMapper, CoursewareTextMapper coursewareTextMapper) {
        this.coursewareMapper = coursewareMapper;
        this.coursewareTextMapper = coursewareTextMapper;
    }

    public List<AgentIndexCoursewareVO> listUserIndex(Long userId) {
        if (userId == null || userId <= 0) {
            throw new BizException(ErrorCode.INVALID_PARAM, "用户编号不合法");
        }
        List<Courseware> coursewares = coursewareMapper.selectParsedForIndex(userId);
        if (coursewares == null || coursewares.isEmpty()) {
            return List.of();
        }

        List<Long> ids = coursewares.stream().map(Courseware::getId).toList();
        List<CoursewareText> texts = coursewareTextMapper.selectByCoursewareIds(ids);
        Map<Long, List<AgentIndexParagraphVO>> paragraphsByCourseware = new HashMap<>();
        for (CoursewareText text : texts) {
            paragraphsByCourseware
                    .computeIfAbsent(text.getCoursewareId(), key -> new ArrayList<>())
                    .add(new AgentIndexParagraphVO(text.getSeq(), text.getSection(), text.getContent()));
        }

        List<AgentIndexCoursewareVO> result = new ArrayList<>(coursewares.size());
        for (Courseware courseware : coursewares) {
            result.add(new AgentIndexCoursewareVO(
                    courseware.getId(),
                    courseware.getUserId(),
                    courseware.getFileName(),
                    paragraphsByCourseware.getOrDefault(courseware.getId(), List.of())
            ));
        }
        return result;
    }
}
