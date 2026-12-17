package com.coursemate.archive.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.archive.entity.Note;
import org.apache.ibatis.annotations.Mapper;

/**
 * 笔记表访问层。
 */
@Mapper
public interface NoteMapper extends BaseMapper<Note> {
}
