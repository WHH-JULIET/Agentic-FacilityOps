import MockAdapter from "axios-mock-adapter";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { api, apiClient } from "./api";

describe("Energy Agent API service", () => {
  let mock: MockAdapter;

  beforeEach(() => {
    mock = new MockAdapter(apiClient);
  });

  afterEach(() => {
    mock.restore();
  });

  it("retrieves the LangGraph agent health contract", async () => {
    mock.onGet("/api/agent/health").reply(200, {
      initialized: true,
      llm_configured: false,
      provider: "rule-based",
    });

    await expect(api.agentHealth()).resolves.toEqual({
      initialized: true,
      llm_configured: false,
      provider: "rule-based",
    });
  });

  it("posts a question and returns structured evidence", async () => {
    const response = {
      conversation_id: "conversation-123",
      answer: "Peak demand was 248,688.24 MW.",
      intent: "peak_demand",
      evidence: [{ timestamp: "2024-05-30T14:00:00", demand_mw: 248688.24 }],
      data: { peak_demand_mw: 248688.24 },
      provider: "rule-based",
    };
    mock
      .onPost("/api/agent/chat", {
        message: "What was the peak demand?",
      })
      .reply(200, response);

    await expect(api.agentChat({ message: "What was the peak demand?" })).resolves.toEqual(
      response,
    );
  });

  it("sends the conversation ID for multi-turn questions", async () => {
    mock.onPost("/api/agent/chat").reply((config) => {
      const payload = JSON.parse(config.data);
      return [
        200,
        {
          conversation_id: payload.conversation_id,
          answer: "The previous day had lower demand.",
          intent: "demand_comparison",
          evidence: [],
          data: {},
          provider: "rule-based",
        },
      ];
    });

    const response = await api.agentChat({
      message: "What about the previous day?",
      conversation_id: "conversation-123",
    });

    expect(response.conversation_id).toBe("conversation-123");
  });
});
