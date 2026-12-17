package com.coursemate.courseware.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.courseware.entity.Courseware;
import org.apache.ibatis.annotations.Mapper;

/**
 * 课件表访问层；逻辑删除由 MyBatis-Plus 的 @TableLogic 统一处理。
 */
@Mapper
public interface CoursewareMapper extends BaseMapper<Courseware> {
}
