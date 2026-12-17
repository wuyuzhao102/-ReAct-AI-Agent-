package com.coursemate.config;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.jdbc.core.JdbcTemplate;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class SchemaMigrationRunnerTest {

    @Mock
    private JdbcTemplate jdbcTemplate;

    @Test
    void addsKnowledgeNodeColumnWhenOldTableMissesIt() {
        when(jdbcTemplate.queryForObject(anyString(), eq(Integer.class))).thenReturn(1, 0);

        new SchemaMigrationRunner(jdbcTemplate).run(null);

        verify(jdbcTemplate).execute(contains("ADD COLUMN knowledge_node_id"));
    }

    @Test
    void skipsWhenColumnAlreadyExists() {
        when(jdbcTemplate.queryForObject(anyString(), eq(Integer.class))).thenReturn(1, 1);

        new SchemaMigrationRunner(jdbcTemplate).run(null);

        verify(jdbcTemplate, never()).execute(anyString());
    }

    @Test
    void skipsWhenWrongQuestionTableDoesNotExist() {
        when(jdbcTemplate.queryForObject(anyString(), eq(Integer.class))).thenReturn(0);

        new SchemaMigrationRunner(jdbcTemplate).run(null);

        verify(jdbcTemplate, never()).execute(anyString());
    }

    @Test
    void doesNotBreakStartupWhenAlterFails() {
        when(jdbcTemplate.queryForObject(anyString(), eq(Integer.class))).thenReturn(1, 0);
        doThrow(new RuntimeException("ALTER denied")).when(jdbcTemplate).execute(anyString());

        new SchemaMigrationRunner(jdbcTemplate).run(null);

        verify(jdbcTemplate).execute(anyString());
    }
}
