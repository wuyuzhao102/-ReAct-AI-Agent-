package com.coursemate.courseware.service;

import com.coursemate.common.api.PageResult;
import com.coursemate.courseware.vo.CoursewareDownload;
import com.coursemate.courseware.vo.CoursewareVO;
import org.springframework.web.multipart.MultipartFile;

/**
 * 课件上传、列表、详情、逻辑删除与原件下载的业务接口。所有操作都以当前用户为归属主体。
 */
public interface CoursewareService {

    CoursewareVO upload(MultipartFile file, String courseName, Long userId);

    PageResult<CoursewareVO> list(Long userId, Integer page, Integer size,
                                  String courseName, Integer parseStatus, String keyword);

    CoursewareVO getDetail(Long id, Long userId);

    void delete(Long id, Long userId);

    CoursewareDownload download(Long id, Long userId);
}
