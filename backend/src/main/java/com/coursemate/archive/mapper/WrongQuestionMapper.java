package com.coursemate.archive.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.archive.entity.WrongQuestion;
import org.apache.ibatis.annotations.Mapper;

/**
 * 错题表访问层。
 */
@Mapper
public interface WrongQuestionMapper extends BaseMapper<WrongQuestion> {
}
