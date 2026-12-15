package com.example.interviewpractice.controller;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.AccountDto;
import com.example.interviewpractice.dto.ChangePasswordRequest;
import com.example.interviewpractice.dto.UpdateProfileRequest;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.AccountService;

import jakarta.validation.Valid;

/** Tài khoản của chính người đang đăng nhập; chỉ cần đăng nhập (mọi role). */
@RestController
@RequestMapping("/account")
public class AccountController {

    private final AccountService accounts;

    public AccountController(AccountService accounts) {
        this.accounts = accounts;
    }

    @GetMapping
    public AccountDto me(@AuthenticationPrincipal AuthUser me) {
        return accounts.me(me.id());
    }

    @PutMapping("/profile")
    public AccountDto updateProfile(@AuthenticationPrincipal AuthUser me,
            @Valid @RequestBody UpdateProfileRequest request) {
        return accounts.updateProfile(me.id(), request);
    }

    @PutMapping("/password")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void changePassword(@AuthenticationPrincipal AuthUser me,
            @Valid @RequestBody ChangePasswordRequest request) {
        accounts.changePassword(me.id(), request);
    }
}
