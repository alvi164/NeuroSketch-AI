package com.neurosketch.backend;

import com.neurosketch.backend.model.DrawingSession;
import com.neurosketch.backend.repository.DrawingSessionRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Smoke tests: the context loads against an in-memory H2 database and the
 * session endpoints round-trip a synthetic payload. No real data is used.
 */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:neurosketch-test;DB_CLOSE_DELAY=-1",
        "spring.datasource.username=sa",
        "spring.datasource.password=",
        "spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.h2.console.enabled=false"
})
@AutoConfigureMockMvc
class BackendApplicationTests {

    @Autowired
    private DrawingSessionRepository repository;

    @Autowired
    private MockMvc mockMvc;

    @Test
    void contextLoadsAndRepositoryRoundTrips() {
        DrawingSession saved = repository.save(
                new DrawingSession("SYNTHETIC_SPIRAL", "SPIRAL", "[]"));
        assertThat(saved.getId()).isNotNull();
        assertThat(repository.findById(saved.getId())).isPresent();
    }

    @Test
    void sessionEndpointsAcceptAndReturnSyntheticPayload() throws Exception {
        mockMvc.perform(post("/api/v1/assessment/sessions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"patientId\":\"SYNTHETIC_SQUARE\","
                                + "\"rawKinematicData\":\"[]\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("success"));

        mockMvc.perform(get("/api/v1/assessment/sessions"))
                .andExpect(status().isOk());
    }

    @Test
    void sessionEndpointRejectsMissingKeys() throws Exception {
        mockMvc.perform(post("/api/v1/assessment/sessions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isBadRequest());
    }
}
