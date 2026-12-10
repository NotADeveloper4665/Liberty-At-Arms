Name:           liberty-at-arms
Version:        1.0.1
Release:        0.1%{?dist}
Summary:        Unofficial GTA IV desktop Vulkan test build
License:        GPL-3.0-only AND BSD-3-Clause
URL:            https://github.com/NotADeveloper4665/Liberty-At-Arms
ExclusiveArch:  x86_64
Requires:       vulkan-loader
Requires:       bash
%global debug_package %{nil}

%description
Native Linux x86-64 test build based on Liberty Recompiled.
Requires a locally supplied compatible Xbox 360 game dump and title update.
This package is for local testing; it does not bundle a disc, XEX or RPF.

%install
test -n "%{?liberty_stage}"
install -d "%{buildroot}"
cp -a "%{liberty_stage}/usr" "%{buildroot}/"

%files
%{_bindir}/liberty-at-arms
%{_datadir}/applications/io.github.NotADeveloper4665.LibertyAtArms.desktop
%{_libdir}/liberty-at-arms
%license %{_datadir}/licenses/%{name}/LibertyRecomp-COPYING
%license %{_datadir}/licenses/%{name}/ReXGlue-LICENSE
